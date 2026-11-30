"""Milestone 2 public provenance, privacy and resumability behavior."""
import json

import pytest

from tp_compass import milestone2 as m2


def test_complete_native_paragraphs_and_separate_consultation_questions():
    chunks = m2.load_chunks()
    published = [c for c in chunks if c.source_id == "oecd-ch7-published-2022"]
    draft = [c for c in chunks if c.source_id == "oecd-ch7-draft-2026"]
    assert {p for c in published for p in c.units if p.startswith("7.")} == {
        f"7.{i}" for i in range(1, 66)}
    assert {p for c in draft for p in c.units if p.startswith("7.")} == {
        f"7.{i}" for i in range(1, 97)}
    benefit = [c for c in published if c.paragraph == "7.6"]
    assert set(p for c in benefit for p in c.pages) == {316, 317}
    cost_plus = [c for c in draft if c.paragraph == "7.59"]
    assert cost_plus and all(c.pages == (20,) for c in cost_plus)
    assert "gross profit" in cost_plus[0].text
    assert all("Questions to public commentators" not in c.text for c in chunks)
    assert any(c.kind == "example" and "Example 21" in c.paragraph for c in draft)
    assert all(c.heading and c.url.startswith("https://www.oecd.org/") for c in chunks)


def test_native_headings_and_per_part_annex_paragraphs_are_exact():
    chunks = m2.load_chunks()
    charge = next(c for c in chunks if c.source_id == m2.DRAFT.id and c.paragraph == "7.45")
    assert charge.heading.startswith("C.1.2.")
    assert "C.1.2." not in charge.text
    example = [c for c in chunks if c.paragraph == "Annex I / Example 21"]
    assert "Annex I paragraph 89" not in example[-1].units
    assert "Annex I paragraph 91" in example[-1].units


def test_fixed_page_maps_follow_included_words_only():
    from dataclasses import replace
    c = m2.controlled_subset(m2.load_chunks())[0]
    long = replace(c, text=" ".join(["first"] * 220 + ["last"] * 10), pages=(316, 317),
                   word_pages=(316,) * 220 + (317,) * 10,
                   word_units=(c.paragraph,) * 230)
    fixed = m2.fixed_chunks([long])
    assert fixed[0].pages == (316,) and fixed[1].pages == (317,)


def test_metrics_reject_missing_pairs_false_locators_and_failed_abstention():
    from dataclasses import asdict
    chunk = m2.load_chunks()[0]
    case = {"expected_passages": [], "expected_status": "insufficient"}
    broken = {"evidence": [chunk], "claims": [{"quote": chunk.text}], "citations": [],
              "status": "supported", "reason": "provenance validated"}
    assert m2.metric(case, broken)["citation_provenance"] is False
    assert m2.metric(case, broken)["quotation_fidelity"] is False
    citation = asdict(chunk) | {"pages": list(chunk.pages), "label": "E1", "url": "https://wrong.example"}
    broken.update(claims=[{"citation": "E1", "quote": chunk.text}], citations=[citation])
    assert m2.metric(case, broken)["citation_provenance"] is False
    failed = {"evidence": [], "claims": [], "citations": [], "status": "insufficient",
              "reason": "Output validation failed after one repair (ValueError); human review required."}
    assert m2.metric(case, failed)["candidate_status_matches"] is False
    assert m2.metric(case, failed)["answer_outcome"] == "generation_validation_failure"


def test_fixed_chunks_keep_exact_word_page_and_unit_provenance():
    paragraphs = m2.load_chunks()
    subset = m2.controlled_subset(paragraphs)
    fixed = m2.fixed_chunks(subset)
    for source in {c.source_id for c in subset}:
        original = " ".join(c.text for c in subset if c.source_id == source).split()
        actual = " ".join(c.text for c in fixed if c.source_id == source).split()
        assert actual == original
    assert all(len(c.text.split()) <= 220 and c.units and c.pages for c in fixed)
    assert not {c.id for c in fixed} & {c.id for c in subset}


def test_typed_question_projection_never_contains_policy_facts():
    projected = m2.public_query("Our SecretCo payroll allocation costs EUR 973421 in France")
    assert "SecretCo" not in projected and "973421" not in projected and "France" not in projected
    assert "allocation" in projected
    assert m2.public_query("What is SecretCo's bank account number?") == ""


def test_embedding_cache_resumes_after_failure_and_keys_actual_model(tmp_path):
    chunks = m2.controlled_subset(m2.load_chunks())[:3]
    calls = []

    def embed(text):
        calls.append(text)
        if len(calls) == 2:
            raise ValueError("interrupted")
        return [0.01] * 1024

    with pytest.raises(ValueError, match="interrupted"):
        m2.cached_vectors(chunks, "model-A", embed, tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 1
    resumed = []
    vectors = m2.cached_vectors(chunks, "model-A", lambda text: resumed.append(text) or [0.01] * 1024, tmp_path)
    assert len(resumed) == 2 and len(vectors) == 3
    m2.cached_vectors(chunks, "model-B", lambda text: resumed.append(text) or [0.01] * 1024, tmp_path)
    assert len(resumed) == 5


def test_candidate_dataset_has_15_review_pending_cases_and_negative_cases():
    candidates = m2.candidates(m2.load_chunks())
    assert len(candidates) == 15 and len({q["id"] for q in candidates}) == 15
    assert all(q["human_verification"] == "awaiting_human_verification" for q in candidates)
    assert sum(q["expected_status"] == "insufficient" for q in candidates) >= 2
    assert any(q["scope"] == "both" for q in candidates)
    for q in candidates:
        for evidence in q["expected_passages"]:
            assert evidence["pages"] and evidence["quote"] and evidence["url"]
    assert "human" in json.dumps(candidates).lower()
