"""Hybrid behavior at external HTTP/model boundaries; no live network in tests."""
import json
from dataclasses import replace

import httpx
import pytest

from tp_compass import hybrid as h
from tp_compass.chapter_vii import load_chunks


def test_rrf_deduplicates_per_branch_and_rewards_agreement():
    ids, scores = h.rrf(["a", "a", "b"], ["b", "c"])
    assert ids[0] == "b"
    assert len(ids) == len(set(ids)) == 3
    assert scores["a"] == pytest.approx(1 / 61)
    assert scores["b"] == pytest.approx(1 / 62 + 1 / 61)


def test_document_schema_rejects_hosted_or_incompatible_settings():
    good = {"name": h.INDEX, "host": "test.svc.pinecone.io", "schema": h.SCHEMA,
            "read_capacity": {"mode": "OnDemand"}, "status": {"ready": True}, "deployment": h.CREATE["deployment"]}
    assert h.validate_document_index(good) == good
    for changed in ({"embed": {"model": "paid"}}, {"read_capacity": {"mode": "Dedicated"}},
                    {"schema": {"fields": {"embedding": {"type": "dense_vector", "dimension": 1536}}}}):
        with pytest.raises(ValueError):
            h.validate_document_index(good | changed)


def test_plan_denial_never_falls_back_upgrades_or_deletes():
    paths = []
    def handler(request):
        paths.append((request.method, request.url.path))
        return httpx.Response(404 if request.method == "GET" else 403, json={"message": "plan"})
    with pytest.raises(ValueError, match="existing plan"):
        h.ensure_index("test-secret", httpx.MockTransport(handler))
    assert paths == [("GET", "/indexes/" + h.INDEX), ("POST", "/indexes")]


def test_both_cloud_branches_use_same_trusted_filters_and_public_query():
    chunks = load_chunks()
    requested = []
    chosen = chunks[0]
    def handler(request):
        payload = json.loads(request.content)
        requested.append(payload)
        return httpx.Response(200, json={"namespace": "test-ns", "matches": [{"_id": chosen.id, "_score": 1}, {"_id": "untrusted"}]})
    docs = h.Documents("test-secret", "test.svc.pinecone.io", "test-ns", chunks,
                       httpx.MockTransport(handler))
    dense = docs.search({"type": "dense_vector", "fields": ["embedding"], "values": [0.1]*1024}, "published")
    keyword = docs.search({"type": "text", "fields": ["body"], "query": "benefit test"}, "published")
    assert dense == keyword == [chosen.id]
    assert requested[0]["filter"] == requested[1]["filter"]
    assert all(p["top_k"] == 12 for p in requested)
    assert "source_id" in json.dumps(requested[0]["filter"])
    assert "sha256" in json.dumps(requested[0]["filter"])
    assert "version" in json.dumps(requested[0]["filter"])


def test_reference_expansion_prioritizes_explicit_annex_and_keeps_scope():
    chunks = load_chunks()
    guidance = next(c for c in chunks if c.source_id == h.DRAFT.id and c.paragraph == "7.71")
    evidence, missing = h.final_evidence("What does draft paragraph 7.71 and Annex I Example 21 say?", [guidance], chunks, "draft")
    assert not missing
    assert any(c.paragraph == "Annex I / Example 21" for c in evidence)
    assert len(evidence) <= 6 and all(c.status == "consultation_draft" for c in evidence)
    assert sum(len(c.text.split()) for c in evidence) <= 1320


def test_private_or_changed_chunk_cannot_be_uploaded():
    chunk = load_chunks()[0]
    docs = h.Documents("test-secret", "test.svc.pinecone.io", "test-ns", [chunk],
                       httpx.MockTransport(lambda r: pytest.fail("Must fail before network")))
    with pytest.raises(ValueError, match="verified public"):
        docs.upsert([replace(chunk, text="private policy")], [[0.1]*1024])


def test_incompatible_existing_index_is_preserved_without_writes():
    calls = []
    def handler(request):
        calls.append(request.method)
        return httpx.Response(200, json={"name": h.INDEX, "schema": {}})
    with pytest.raises(ValueError):
        h.ensure_index("test-secret", httpx.MockTransport(handler))
    assert calls == ["GET"]


def test_unknown_requested_locator_abstains_and_changed_ranked_text_is_rejected():
    chunks = load_chunks()
    original = chunks[0]
    evidence, missing = h.final_evidence("Explain draft paragraph 7.999 and Example 99", [], chunks, "draft")
    assert missing and evidence == []
    evidence, _ = h.final_evidence("benefit test", [replace(original, text="invented")], chunks, "published")
    assert all(c in chunks and c.text != "invented" for c in evidence)


def test_normal_research_graph_executes_both_branches_and_keeps_private_query_local():
    from tp_compass import services
    from tp_compass.milestone2 import Research
    from tp_compass.reranker import LocalReranker
    chunks = load_chunks()
    chosen = next(c for c in chunks if c.source_id == h.EDITIONS[0].id and c.paragraph == "7.6")
    cloud, local = [], []
    def pc_handler(request):
        cloud.append(json.loads(request.content))
        return httpx.Response(200, json={"namespace": "test-ns", "matches": [{"_id": chosen.id, "_score": 1}]})
    def local_handler(request):
        body = json.loads(request.content)
        local.append(body)
        if request.url.path == "/api/embed":
            return httpx.Response(200, json={"embeddings": [[0.1]*1024]})
        return httpx.Response(200, json={"done": True, "done_reason": "stop", "message": {
            "content": json.dumps({"status": "supported", "selections": ["E1.S1"]})}})
    research = Research.__new__(Research)
    research.chunks = chunks
    research.ollama = services.Ollama(httpx.MockTransport(local_handler))
    docs = h.Documents("test-key", "test.svc.pinecone.io", "test-ns", chunks, httpx.MockTransport(pc_handler))
    research._hybrid = h.Retrieval(research, docs, LocalReranker())
    answer = research.answer("SecretCo spends EUR 999999; what is the benefit test?", "published")
    assert answer["status"] == "supported" and answer["citations"]
    assert {p["score_by"][0]["type"] for p in cloud} == {"text", "dense_vector"}
    assert "SecretCo" not in json.dumps(cloud) and "999999" not in json.dumps(cloud)
    assert "SecretCo" not in local[0]["input"]
    assert "SecretCo" in json.dumps(local[-1])
    assert len(answer["evidence"]) <= 6
    assert answer["retrieval"]["reranked_ids"]


def test_document_ingestion_reuses_identical_records_and_rejects_conflicts():
    from tp_compass.hybrid_run import ingest
    chunk = load_chunks()[0]
    writes, records = [], {}
    def handler(request):
        body = json.loads(request.content)
        if request.url.path.endswith("/fetch"):
            return httpx.Response(200, json={"namespace": "test-ns", "documents": records.copy()})
        writes.append(body)
        records.update({c["_id"]: c for c in body["documents"]})
        return httpx.Response(200, json={"upserted_count": len(body["documents"])})
    docs = h.Documents("test-key", "test.svc.pinecone.io", "test-ns", [chunk], httpx.MockTransport(handler))
    assert ingest(docs, [chunk], [[0.1]*1024])["uploaded_this_run"] == 1
    assert ingest(docs, [chunk], [[0.1]*1024])["uploaded_this_run"] == 0
    records[chunk.id]["body"] = "conflicting data"
    with pytest.raises(ValueError, match="conflict"):
        ingest(docs, [chunk], [[0.1]*1024])
    assert len(writes) == 1


@pytest.mark.parametrize("reply", [{}, {"documents": {}, "namespace": "wrong-ns"}])
def test_bad_fetch_response_never_causes_an_upsert(reply):
    from tp_compass.hybrid_run import ingest
    chunk = load_chunks()[0]
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json=reply)
    docs = h.Documents("test-key", "test.svc.pinecone.io", "test-ns", [chunk], httpx.MockTransport(handler))
    with pytest.raises(ValueError):
        ingest(docs, [chunk], [[0.1]*1024])
    assert len(calls) == 1 and calls[0].endswith("/fetch")


def test_ingest_command_does_not_trigger_evaluation(monkeypatch):
    from tp_compass import milestone2, hybrid_run
    calls = []
    monkeypatch.setattr(milestone2, "Research", lambda: object())
    monkeypatch.setattr(hybrid_run, "run_milestone", lambda research, **kwargs: calls.append(kwargs))
    monkeypatch.setattr("sys.argv", ["tp_compass.milestone2", "ingest"])
    assert milestone2.main() == 0
    assert calls == [{"evaluate_questions": False}]


def test_explicit_comparison_needs_both_editions():
    chunks = load_chunks()
    published = next(c for c in chunks if c.source_id == h.EDITIONS[0].id and c.paragraph == "7.6")
    published_only = [c for c in chunks if c.source_id == h.EDITIONS[0].id]
    evidence, missing = h.final_evidence("Compare published and draft benefit tests", [published], published_only, "both")
    assert missing


def test_locator_only_query_is_projected_without_raw_number():
    from tp_compass.milestone2 import Research
    chunks = load_chunks()
    class NoCloud:
        allowed = {c.id: c for c in chunks}
        namespace = "test"
        def search(self, scoring, scope):
            if scoring["type"] == "text":
                assert "7.6" not in scoring["query"]
                assert scoring["query"]
            return []
    class Local:
        def embed(self, text):
            return [0.1] * 1024
    class Ranker:
        def rank(self, question, evidence):
            return evidence, {}
    research = Research.__new__(Research)
    research.chunks, research.ollama = chunks, Local()
    evidence, _ = h.Retrieval(research, NoCloud(), Ranker()).retrieve("What does paragraph 7.6 say?", "published")
    assert any(c.paragraph == "7.6" for c in evidence)


def test_index_validation_requires_fixed_deployment():
    good = {"name": h.INDEX, "host": "test.svc.pinecone.io", "schema": h.SCHEMA,
            "read_capacity": {"mode": "OnDemand"}, "deployment": {"deployment_type": "managed", "cloud": "aws", "region": "us-west-2"}}
    with pytest.raises(ValueError):
        h.validate_document_index(good)


def test_modified_tokenizer_cannot_be_resealed(tmp_path, monkeypatch):
    import shutil
    from tp_compass import reranker
    original = reranker.FOLDER
    for name in reranker.FILES:
        filename = name.split("/")[-1]
        shutil.copyfile(original / filename, tmp_path / filename)
    tokenizer_path = tmp_path / "tokenizer.json"
    tokenizer_path.write_bytes(tokenizer_path.read_bytes() + b"\n")
    monkeypatch.setattr(reranker, "FOLDER", tmp_path)
    with pytest.raises(ValueError):
        reranker.setup()
    # Missing required files in a manifest must fail before loading any tokenizer.
    (tmp_path / "manifest.json").write_text(json.dumps({"settings": reranker.SETTINGS,
        "files": {"model_quint8_avx2.onnx": reranker.ONNX_SHA}}))
    with pytest.raises(ValueError):
        reranker.LocalReranker()


def test_ready_configuration_cannot_redirect_namespace(tmp_path, monkeypatch):
    from tp_compass import hybrid_run
    class Research:
        digest = "test-digest"
        chunks = load_chunks()
        key = "test-key"
    config = tmp_path / "configuration.json"
    monkeypatch.setattr(hybrid_run, "CONFIG", config)
    config.write_text(json.dumps({"ready": True, "identity": hybrid_run.identity(Research),
        "index": h.INDEX, "namespace": "wrong", "host": "test.svc.pinecone.io"}))
    with pytest.raises(ValueError, match="namespace"):
        hybrid_run.load_retrieval(Research)
