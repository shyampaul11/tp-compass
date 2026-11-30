"""Behavioral contracts: real parsing/graph/validation, HTTP doubled only at network edge."""
import importlib.util
import json
import hashlib
import os
import subprocess
import sys

import httpx
import pytest
from reportlab.pdfgen import canvas


def api():
    if importlib.util.find_spec("tp_compass") is None:
        pytest.fail("Milestone implementation is missing")
    from tp_compass import corpus, services, workflow
    return corpus, services, workflow


def test_extract_keeps_native_paragraph_and_cross_page_locator(tmp_path):
    corpus, _, _ = api()
    path = tmp_path / "public.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.drawString(60, 700, "7.13. Economic value for the recipient.")
    pdf.showPage()
    pdf.drawString(60, 700, "An independent enterprise would be willing to pay.")
    pdf.drawString(60, 660, "7.14. Next paragraph not selected.")
    pdf.save()
    source = corpus.Source("test", "Test", "v1", "consultation_draft", "Draft", "OECD",
                           "https://www.oecd.org/test.pdf", path.name,
                           hashlib.sha256(path.read_bytes()).hexdigest(), (1, 2), ("7.13",), "oecd")
    chunks = corpus.extract_chunks(path, source)
    assert len(chunks) == 1
    assert chunks[0].paragraph == "7.13"
    assert chunks[0].pages == (1, 2)
    assert "independent enterprise" in chunks[0].text
    assert "Next paragraph" not in chunks[0].text


def test_changed_or_private_pdf_is_rejected_before_extraction(tmp_path):
    corpus, _, _ = api()
    path = tmp_path / "policy.pdf"
    path.write_bytes(b"FICTIONAL PRIVATE POLICY")
    with pytest.raises(ValueError, match="hash"):
        corpus.extract_chunks(path, corpus.SOURCES[0])


def test_empty_retrieval_abstains_without_generation():
    _, _, workflow = api()
    def forbidden(*args):
        pytest.fail("Generation must not run without evidence")
    result = workflow.run("public question", lambda q: [], forbidden)
    assert result["status"] == "insufficient"
    assert not result["citations"]


def evidence(corpus):
    return corpus.Chunk("unit-1", "dutch", "Dutch translation", "v2022", "published_translation",
                       "Unofficial English translation; Dutch original prevails", "NL",
                       "https://www.government.nl/test.pdf", "hash", "6", (18,), 1,
                       "An activity adds economic or commercial value to the recipient.")


def test_graph_returns_only_verifiable_quotes_and_locators():
    corpus, _, workflow = api()
    chunk = evidence(corpus)
    result = workflow.run("public question", lambda q: [chunk],
                          lambda q, e, err: {"status": "supported", "claims": [
                              {"citation": "E1", "quote": chunk.text}]})
    assert result["status"] == "supported"
    assert result["citations"][0]["pages"] == [18]
    assert result["citations"][0]["paragraph"] == "6"
    assert result["claims"][0]["quote"] == chunk.text


@pytest.mark.parametrize("bad", [
    {"status": "supported", "claims": [{"citation": "E99", "quote": "Invented citation text"}]},
    {"status": "supported", "claims": [{"citation": "E1", "quote": "Unsupported invented facts"}]},
    {"status": "supported", "claims": []},
    {"status": "supported", "claims": "wrong type"},
])
def test_invalid_model_output_gets_one_repair_then_abstains(bad):
    corpus, _, workflow = api()
    attempts = []
    def generate(q, e, err):
        attempts.append(err)
        return bad
    result = workflow.run("public question", lambda q: [evidence(corpus)], generate)
    assert result["status"] == "insufficient"
    assert len(attempts) == 2
    assert not result["citations"]


def test_pinecone_request_has_snapshot_scope_and_no_raw_question():
    _, services, _ = api()
    requests = []
    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"matches": [], "namespace": "snapshot", "usage": {}})
    pc = services.Pinecone("test-key", "https://example.svc.us-east-1.pinecone.io",
                           "snapshot", transport=httpx.MockTransport(respond))
    assert pc.query([0.0] * 1024, "published_translation") == []
    assert requests[0]["namespace"] == "snapshot"
    assert requests[0]["filter"] == {"status": {"$eq": "published_translation"}}
    assert "text" not in requests[0]
    assert "query" not in requests[0]


def test_api_key_cannot_be_sent_to_non_pinecone_host():
    _, services, _ = api()
    with pytest.raises(ValueError, match="Pinecone"):
        services.Pinecone("secret", "https://example.com", "snapshot")


def test_ollama_rejects_wrong_embedding_dimensions():
    _, services, _ = api()
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={
        "embeddings": [[0.0] * 384], "model": "qwen3-embedding:0.6b"}))
    ollama = services.Ollama(transport=transport)
    with pytest.raises(ValueError, match="1024"):
        ollama.embed("public text")


def test_ollama_rejects_truncation():
    _, services, _ = api()
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={
        "message": {"role": "assistant", "content": '{}'},
        "done": True, "done_reason": "length"}))
    with pytest.raises(ValueError, match="truncated"):
        services.Ollama(transport=transport).generate("q", [], "")


def test_cli_rejects_free_text_before_any_network_call(capsys):
    if importlib.util.find_spec("tp_compass.__main__") is None:
        pytest.fail("The restricted CLI is missing")
    from tp_compass.__main__ import main
    with pytest.raises(SystemExit) as result:
        main(["ask", "CONFIDENTIAL company policy contents"])
    assert result.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_unknown_pinecone_ids_cannot_become_local_evidence():
    if importlib.util.find_spec("tp_compass.__main__") is None:
        pytest.fail("The restricted CLI is missing")
    from tp_compass.__main__ import verified_matches
    assert verified_matches([{"id": "foreign-private-data", "score": 0.99}], [],
                            "published_translation") == []


def test_upload_of_non_allowlisted_text_is_blocked_before_http():
    corpus, services, _ = api()
    def forbidden(request):
        pytest.fail("Private chunk must never reach HTTP")
    pc = services.Pinecone("key", "example.svc.us-east-1.pinecone.io", "snapshot",
                           transport=httpx.MockTransport(forbidden))
    with pytest.raises(ValueError, match="verified public"):
        pc.upsert([evidence(corpus)], [[0.0] * 1024])


def test_inherited_tracing_flags_and_outer_context_cannot_enable_cloud_tracing():
    env = dict(os.environ)
    for name in ("LANGSMITH_TRACING_V2", "LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2",
                 "LANGCHAIN_TRACING", "LANGCHAIN_HANDLER"):
        env[name] = "true"
    script = '''
import tp_compass
from langsmith import utils, tracing_context
assert not utils.tracing_is_enabled(), "inherited tracing was enabled"
from tp_compass import workflow
with tracing_context(enabled=True):
    def retrieve(q):
        assert not utils.tracing_is_enabled(), "outer tracing context leaked into graph"
        return []
    result = workflow.run("public", retrieve, lambda *a: None)
assert result["status"] == "insufficient"
'''
    result = subprocess.run([sys.executable, "-c", script], env=env,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_footnote_does_not_interrupt_cross_page_body_quote(tmp_path):
    corpus, _, _ = api()
    path = tmp_path / "footnote.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.setFont("Helvetica", 12)
    pdf.drawString(60, 700, "7.13. An enterprise would consider whether")
    pdf.setFont("Helvetica", 8)
    pdf.drawString(60, 40, "1 FOOTNOTE MUST NOT ENTER THE BODY")
    pdf.showPage()
    pdf.setFont("Helvetica", 12)
    pdf.drawString(60, 700, "to perform the activity itself.")
    pdf.drawString(60, 650, "7.14. Next paragraph.")
    pdf.save()
    source = corpus.Source("test", "Test", "v1", "consultation_draft", "Draft", "OECD",
                           "https://www.oecd.org/test.pdf", path.name,
                           hashlib.sha256(path.read_bytes()).hexdigest(), (1, 2), ("7.13",), "oecd")
    chunk = corpus.extract_chunks(path, source)[0]
    assert chunk.text == "An enterprise would consider whether to perform the activity itself."
    assert chunk.pages == (1, 2)


def test_namespace_changes_when_embedding_revision_changes():
    corpus, _, _ = api()
    assert corpus.namespace("revision-a") != corpus.namespace("revision-b")


def test_allowed_public_upsert_sends_metadata_and_vectors_without_local_paths():
    corpus, services, _ = api()
    chunk = evidence(corpus)
    sent = []
    def respond(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"upsertedCount": 1})
    pc = services.Pinecone("key", "example.svc.us-east-1.pinecone.io", "snapshot",
                           transport=httpx.MockTransport(respond), allowed_chunks=[chunk])
    assert pc.upsert([chunk], [[0.0] * 1024]) == 1
    assert sent[0]["vectors"][0]["metadata"]["pages"] == ["18"]
    assert sent[0]["vectors"][0]["metadata"]["status"] == "published_translation"
    assert "local_path" not in sent[0]["vectors"][0]["metadata"]
    assert len(sent[0]["vectors"][0]["values"]) == 1024


def test_bad_vector_never_reaches_pinecone_http():
    _, services, _ = api()
    def forbidden(request):
        pytest.fail("Invalid vector reached HTTP")
    pc = services.Pinecone("key", "example.svc.us-east-1.pinecone.io", "snapshot",
                           transport=httpx.MockTransport(forbidden))
    with pytest.raises(ValueError, match="1024"):
        pc.query([0.0] * 384, "published_translation")


def test_generation_uses_sentence_ids_to_preserve_exact_unicode_source_text():
    corpus, services, _ = api()
    chunk = corpus.Chunk("unit", "draft", "Draft", "v1", "consultation_draft", "Draft",
                         "OECD", "https://www.oecd.org/test.pdf", "hash", "7.13", (8,), 1,
                         'This assessment is known as the “benefit test”. An independent enterprise would pay.')
    response = {"message": {"role": "assistant", "content": json.dumps({
        "status": "supported", "selections": ["E1.S1"]})}, "done": True, "done_reason": "stop"}
    client = services.Ollama(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json=response)))
    result = client.generate("public", [chunk], "")
    assert result["claims"] == [{"citation": "E1", "quote": 'This assessment is known as the “benefit test”.'}]
