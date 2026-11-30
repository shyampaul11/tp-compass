"""Provisioning must preserve existing resources and never opt into hosted embedding."""
import importlib.util
import json

import httpx
import pytest


def setup_module_api():
    if importlib.util.find_spec("tp_compass.connect_pinecone") is None:
        pytest.fail("Safe Pinecone connection helper is missing")
    from tp_compass import connect_pinecone
    return connect_pinecone


def description(**changes):
    data = {"name": "tp-compass-mvp", "dimension": 1024, "metric": "cosine",
            "vector_type": "dense", "host": "tp-compass-mvp-test.svc.us-east-1.pinecone.io",
            "status": {"ready": True},
            "spec": {"serverless": {"cloud": "aws", "region": "us-east-1"}}}
    data.update(changes)
    return data


def test_compatible_existing_index_is_reused_without_writes():
    api = setup_module_api()
    seen = []
    def respond(request):
        seen.append(request.method)
        return httpx.Response(200, json=description())
    result, created = api.ensure_index("fake", transport=httpx.MockTransport(respond))
    assert not created
    assert result["dimension"] == 1024
    assert seen == ["GET"]


def test_create_uses_legacy_vector_contract_without_model_schema_or_paid_extras():
    api = setup_module_api()
    requests = []
    def respond(request):
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(404, json={})
        return httpx.Response(201 if request.method == "POST" else 200, json=description())
    _, created = api.ensure_index("fake", transport=httpx.MockTransport(respond))
    assert created
    body = json.loads(next(r.content for r in requests if r.method == "POST"))
    assert body == {"name": "tp-compass-mvp", "dimension": 1024, "metric": "cosine",
                    "vector_type": "dense", "spec": {"serverless": {
                        "cloud": "aws", "region": "us-east-1"}}}
    assert all(r.method in ("GET", "POST") for r in requests)
    assert all(r.url.host == "api.pinecone.io" for r in requests)
    assert all(r.url.path in ("/indexes", "/indexes/tp-compass-mvp") for r in requests)


@pytest.mark.parametrize("changes", [
    {"dimension": 1536}, {"metric": "dotproduct"}, {"vector_type": "sparse"},
    {"embed": {"model": "hosted-model"}}, {"schema": {"fields": {"text": {"type": "string"}}}},
    {"spec": {"serverless": {"read_capacity": {"mode": "Dedicated"}}}},
])
def test_incompatible_existing_index_is_preserved(changes):
    api = setup_module_api()
    seen = []
    def respond(request):
        seen.append(request.method)
        return httpx.Response(200, json=description(**changes))
    with pytest.raises(ValueError):
        api.ensure_index("fake", transport=httpx.MockTransport(respond))
    assert seen == ["GET"]


def test_plan_rejection_stops_without_upgrade_or_deletion():
    api = setup_module_api()
    seen = []
    def respond(request):
        seen.append((request.method, request.url.path))
        return httpx.Response(404 if len(seen) == 1 else 403, json={"message": "fake quota"})
    with pytest.raises(ValueError, match="403"):
        api.ensure_index("fake", transport=httpx.MockTransport(respond))
    assert seen == [("GET", "/indexes/tp-compass-mvp"), ("POST", "/indexes")]


def test_conflicting_existing_vector_is_not_overwritten():
    api = setup_module_api()
    from tp_compass.corpus import Chunk
    c = Chunk("id", "public", "Public", "v1", "consultation_draft", "Draft", "OECD",
              "https://www.oecd.org/x", "sha", "7.13", (8,), 1, "public text")
    with pytest.raises(ValueError, match="conflict"):
        api.verify_existing({"id": {"metadata": {"text": "existing different data"},
                                         "values": [0.0] * 1024}}, [c], [[0.0] * 1024])
