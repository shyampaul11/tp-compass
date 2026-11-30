"""Regression at the normal Research.answer boundary; no external/model calls."""
import json

import httpx
import pytest

from tp_compass import services
from tp_compass.chapter_vii import load_chunks, PUBLISHED
from tp_compass.hybrid import final_evidence
from tp_compass.milestone2 import CASE_DEFINITIONS, Research


def replay(cid):
    chunks = load_chunks()
    lookup = {c.id: c for c in chunks}
    definition = next(c for c in CASE_DEFINITIONS if c[0] == cid)
    question = definition[1]
    # A minimal search miss: only the first provision was ranked. Production
    # local reference expansion must restore the other sealed primary units.
    ranked = [next(c for c in lookup.values() if c.source_id == PUBLISHED.id
                   and c.paragraph == definition[3][0][1])]
    evidence, missing = final_evidence(question, ranked, chunks, "published")
    assert not missing
    return chunks, question, evidence


def quotation(evidence, unit):
    i, c = next((i, c) for i, c in enumerate(evidence, 1) if c.source_id == PUBLISHED.id and c.paragraph == unit)
    return {"citation": f"E{i}", "quote": services.evidence_spans(c.text)[0]}


def research_with(chunks, evidence, selector):
    research = Research.__new__(Research)
    research.chunks = chunks
    research.retrieve = lambda *args, **kwargs: (evidence, {"pipeline": "saved-rank offline replay"})
    research.ollama = type("Selector", (), {"generate": staticmethod(selector)})()
    return research


@pytest.mark.parametrize("cid,units", [("R07", ("7.16", "7.17", "7.18")),
                                      ("R08", ("7.59", "7.60")),
                                      ("R09", ("7.31", "7.32"))])
def test_normal_answer_repairs_omitted_primary_quote_with_existing_allowance(cid, units):
    chunks, question, evidence = replay(cid)
    calls = []
    def select(q, supplied, error):
        calls.append(error)
        picked = units[:-1] if len(calls) == 1 else units
        return {"status": "supported", "claims": [quotation(supplied, u) for u in picked]}
    answer = research_with(chunks, evidence, select).answer(question)
    assert len(calls) == 2
    assert units[-1] in calls[1]
    assert answer["status"] == "supported"
    assert not answer["coverage"]["missing_cited_primary_units"]
    assert answer["generation_attempts"] == 2
    assert all(c["quote"] in ref["text"] for c, ref in zip(answer["claims"], answer["citations"]))


def test_exhausted_coverage_repair_preserves_partial_without_fabricated_quotes():
    chunks, question, evidence = replay("R07")
    calls = []
    def select(q, supplied, error):
        calls.append(error)
        return {"status": "supported", "claims": [quotation(supplied, "7.16")]}
    answer = research_with(chunks, evidence, select).answer(question)
    assert len(calls) == 2 and answer["status"] == "partial"
    assert len(answer["claims"]) == 1
    assert answer["coverage"]["missing_cited_primary_units"]
    assert "human review" in answer["reason"].lower()


def test_bad_repair_retains_provenance_valid_partial_and_shares_retry_budget():
    chunks, question, evidence = replay("R09")
    calls = []
    def select(q, supplied, error):
        calls.append(error)
        return {"status": "supported", "claims": [quotation(supplied, "7.31")]} if len(calls) == 1 else {
            "status": "supported", "claims": [{"citation": "E999", "quote": "An invented quotation must never be returned."}]}
    answer = research_with(chunks, evidence, select).answer(question)
    assert len(calls) == 2 and answer["status"] == "partial"
    assert all(c["citation"] != "E999" for c in answer["claims"])


def test_absent_retrieved_unit_cannot_be_repaired_by_inventing_or_inserting_it():
    chunks, question, evidence = replay("R08")
    evidence = [c for c in evidence if c.paragraph != "7.60"]
    calls = []
    def select(q, supplied, error):
        calls.append(error)
        return {"status": "supported", "claims": [quotation(supplied, "7.59")]}
    answer = research_with(chunks, evidence, select).answer(question)
    assert answer["status"] == "partial" and len(calls) == 1
    assert not any(c["paragraph"] == "7.60" for c in answer["citations"])


def test_explicit_negative_selection_is_not_forced_into_a_coverage_answer():
    chunks, question, evidence = replay("R07")
    calls = []
    def select(*args):
        calls.append(True)
        return {"status": "insufficient", "claims": []}
    answer = research_with(chunks, evidence, select).answer(question)
    assert answer["status"] == "insufficient" and not answer["claims"] and len(calls) == 1


def test_schema_failure_and_coverage_omission_share_one_repair_allowance():
    chunks, question, evidence = replay("R09")
    calls = []
    def select(q, supplied, error):
        calls.append(error)
        return {"status": "invalid"} if len(calls) == 1 else {
            "status": "supported", "claims": [quotation(supplied, "7.31")]}
    answer = research_with(chunks, evidence, select).answer(question)
    assert len(calls) == 2 and answer["status"] == "partial"
    assert answer["generation_attempts"] == 2


def test_prompt_explicitly_groups_primary_units_and_keeps_original_bounds():
    _, question, evidence = replay("R07")
    requests = []
    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        payload = json.loads(body["messages"][1]["content"])
        selection_schema = body["format"]["properties"]["selections"]
        assert selection_schema["type"] == "object"
        selected = {g["selection_key"]: g["sentence_ids"][0] for g in payload["required_primary_coverage"]}
        return httpx.Response(200, json={"done": True, "done_reason": "stop", "message": {
            "content": json.dumps({"status": "supported", "selections": selected})}})
    result = services.Ollama(httpx.MockTransport(handler)).generate(question, evidence, "")
    payload = json.loads(requests[0]["messages"][1]["content"])
    assert {g["paragraph"] for g in payload["required_primary_coverage"]} == {"7.16", "7.17", "7.18"}
    assert all(g["source_id"] == PUBLISHED.id for g in payload["required_primary_coverage"])
    assert len(result["claims"]) == 3
    assert len(requests[0]["format"]["properties"]["selections"]["properties"]) <= 4
    assert requests[0]["options"]["num_predict"] == 600


def test_primary_selection_slots_allow_unresolved_but_reject_another_paragraph_id():
    _, question, evidence = replay("R07")
    invalid = [False]
    abstain = [False]
    def handler(request):
        body = json.loads(request.content)
        groups = json.loads(body["messages"][1]["content"])["required_primary_coverage"]
        assert body["format"]["properties"]["selections"]["type"] == "object"
        selected = {g["selection_key"]: g["sentence_ids"][0] for g in groups}
        selected[groups[-1]["selection_key"]] = groups[0]["sentence_ids"][0] if invalid[0] else "UNRESOLVED"
        if abstain[0]:
            selected = {g["selection_key"]: "UNRESOLVED" for g in groups}
        return httpx.Response(200, json={"done": True, "done_reason": "stop", "message": {
            "content": json.dumps({"status": "insufficient" if abstain[0] else "supported", "selections": selected})}})
    ollama = services.Ollama(httpx.MockTransport(handler))
    result = ollama.generate(question, evidence, "")
    assert len(result["claims"]) == 2
    abstain[0] = True
    assert ollama.generate(question, evidence, "") == {"status": "insufficient", "claims": []}
    abstain[0] = False
    invalid[0] = True
    with pytest.raises(ValueError, match="invalid JSON"):
        ollama.generate(question, evidence, "")
