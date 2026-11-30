"""Human gates, private state, tools and coverage behavior (no live network)."""
from decimal import Decimal

import pymupdf
import pytest

from tp_compass import assessment as a
from tp_compass import coverage as c
from tp_compass.chapter_vii import load_chunks, PUBLISHED, DRAFT


def policy_bytes():
    document = pymupdf.open()
    for text in ("Services: IT and payroll. Provider: Alpha. Recipients: Beta. Expected benefit: operational support.",
                 "Shareholder and mixed activities are separated. Duplication and incidental benefits are reviewed. On-call services are documented.",
                 "Direct and indirect allocation charging applies. Pricing cost base and mark-up require approval. Low-value services and documentation contracts are reviewed."):
        page = document.new_page()
        page.insert_text((50, 60), text)
    return document.tobytes()


def test_primary_definitions_survive_comparison_selection_and_one_sided_output_is_partial():
    chunks = load_chunks()
    question = "Compare the published and draft benefit tests"
    required = c.primary_passages(question, chunks, "both")
    assert {(p.source_id, p.paragraph) for p in required} == {(PUBLISHED.id, "7.6"), (DRAFT.id, "7.13")}
    draft = next(p for p in required if p.source_id == DRAFT.id)
    from dataclasses import asdict
    answer = {"status": "supported", "claims": [{"citation": "E1", "quote": draft.text[:80]}],
              "citations": [asdict(draft)], "reason": "validated"}
    checked = c.enforce_answer(question, "both", answer, chunks)
    assert checked["status"] == "partial"
    assert "incomplete" in checked["reason"].lower() and checked["claims"]


def test_evidence_spans_remain_exact_and_within_quote_bounds():
    from tp_compass.services import evidence_spans
    text = "Short. " + "important documented services " * 150
    spans = evidence_spans(text)
    assert spans and all(20 <= len(p) <= 1400 and p in text for p in spans)


class FakeBackend:
    def __init__(self, invalid=False):
        self.invalid = invalid
        self.calls = []
        self.chunks = load_chunks()
    def snapshot(self):
        return {"test": "sealed-public"}
    def search(self, area, scope):
        self.calls.append((area["id"], scope))
        source = PUBLISHED.id if scope == "published" else DRAFT.id
        chunk = next(p for p in self.chunks if p.source_id == source)
        from dataclasses import asdict
        return [asdict(chunk)]
    def synthesize(self, area, facts, passages, published, proposed, error=""):
        if self.invalid:
            return {"verdict": "unsupported-new-type"}
        return {"verdict": "insufficient_information", "policy_refs": [passages[0]["id"]] if passages else [],
            "published_refs": ["U1"], "proposed_refs": ["D1"],
            "reason": "Interpretation requires review of the confirmed policy and available guidance.",
            "proposed_impact": "Proposed guidance is separate and not adopted guidance.", "gaps": []}
    def resolve(self, cid):
        from dataclasses import asdict
        return next((asdict(p) for p in self.chunks if p.id == cid), None)


def make_app(tmp_path, **kwargs):
    from tp_compass.private_store import Store
    backend = FakeBackend(**kwargs)
    return a.Application(Store(tmp_path / "private", verify_acl=False), lambda: backend, background=False), backend


def confirm_all(app, record):
    app.confirm_facts(record["id"], record["revision"], record["facts"], confirmed=True)
    record = app.store.get(record["id"])
    app.answer_clarifications(record["id"], record["revision"], {q["id"]: "Unknown" for q in record["clarifications"]})
    return app.store.get(record["id"])


def test_native_graph_human_gates_full_ten_areas_and_revision_approval(tmp_path):
    app, backend = make_app(tmp_path)
    record = app.create_policy("fictional.pdf", policy_bytes())
    assert record["state"] == "awaiting_fact_confirmation" and not backend.calls
    with pytest.raises(ValueError):
        app.confirm_facts(record["id"], 1, record["facts"], confirmed=False)
    record = confirm_all(app, record)
    assert record["state"] == "awaiting_review" and len(record["findings"]) == 10
    assert set(record["findings"][2]["subchecks"]) == {"shareholder", "mixed"}
    assert record["approval"] is None and record["budgets"]["searches"] <= 30
    with pytest.raises(ValueError):
        app.approve(record["id"], 99, confirmed=True)
    with pytest.raises(ValueError):
        app.approve(record["id"], 1, confirmed=False)
    approved = app.approve(record["id"], 1, confirmed=True)
    assert approved["state"] == "approved" and approved["approval"]["revision"] == 1
    revised = app.revise(record["id"], "Correct a confirmed policy fact")
    assert revised["revision"] == 2 and revised["state"] == "awaiting_fact_confirmation" and revised["approval"] is None
    assert revised["budgets"]["searches"] == record["budgets"]["searches"]


def test_invalid_synthesis_pauses_after_shared_repair_and_preserves_attempts(tmp_path):
    app, backend = make_app(tmp_path, invalid=True)
    record = confirm_all(app, app.create_policy("fictional.pdf", policy_bytes()))
    assert record["state"] == "paused" and not record["findings"]
    operations = record["budgets"]["operations"]
    assert max(op["attempts"] for key, op in operations.items() if "synthesize" in key) == 2
    assert any(event.get("kind") == "operation_failed" for event in record["events"])


def test_budget_exhaustion_persists_and_unknowns_cannot_become_supported(tmp_path):
    app, backend = make_app(tmp_path)
    record = app.create_policy("fictional.pdf", policy_bytes())
    def exhaust(r):
        r["budgets"]["searches"] = 30
    app.store.mutate(record["id"], exhaust)
    record = confirm_all(app, app.store.get(record["id"]))
    assert record["state"] == "paused" and record["budgets"]["searches"] == 30
    assert not backend.calls


def test_calculator_requires_supplied_confirmed_inputs_and_never_selects_markup():
    value = a.calculate_service_charge("1000", "25", "5", "EUR", confirmed=True)
    assert Decimal(str(value["result"])) == Decimal("262.50")
    assert value["currency"] == "EUR" and value["formula"]
    with pytest.raises(ValueError):
        a.calculate_service_charge("1000", "25", "", "EUR", confirmed=True)
    with pytest.raises(ValueError):
        a.calculate_service_charge("1000", "25", "5", "EUR", confirmed=False)


def test_case_law_tool_reports_unavailable_without_fabricated_cases():
    assert a.case_law_gap()["status"] == "unavailable"
    assert not a.case_law_gap()["evidence"]


def test_material_unknowns_are_clarified_and_preserved(tmp_path):
    app, _ = make_app(tmp_path)
    record = app.create_policy("fictional.pdf", policy_bytes())
    facts = [f | {"value": None} if f["id"] == "benefits" else f for f in record["facts"]]
    record = app.confirm_facts(record["id"], 1, facts, confirmed=True)
    assert any(q["id"] == "benefits" for q in record["clarifications"])
    app.answer_clarifications(record["id"], 1, {q["id"]: "Unknown" for q in record["clarifications"]})
    record = app.store.get(record["id"])
    benefit = next(f for f in record["findings"] if f["area"] == 2)
    assert benefit["status"] == "insufficient_information"
    assert any("unknown" in gap.lower() for gap in benefit["gaps"])


def test_cancel_discards_inflight_model_result_and_never_approves(tmp_path):
    import threading
    entered, release = threading.Event(), threading.Event()
    app, backend = make_app(tmp_path)
    original = backend.synthesize
    def blocked(*args, **kwargs):
        entered.set()
        assert release.wait(15)
        return original(*args, **kwargs)
    backend.synthesize = blocked
    app.background = True
    record = app.create_policy("fictional.pdf", policy_bytes())
    record = app.confirm_facts(record["id"], 1, record["facts"], confirmed=True)
    app.answer_clarifications(record["id"], 1, {q["id"]: "Unknown" for q in record["clarifications"]})
    assert entered.wait(15)
    app.cancel(record["id"])
    release.set()
    app.jobs[record["id"]].join(15)
    saved = app.store.get(record["id"])
    assert saved["state"] == "cancelled" and saved["approval"] is None and not saved["findings"]


def test_all_fixed_area_queries_have_correct_safe_projection():
    from tp_compass.milestone2 import public_query
    assert all(public_query(area["query"]) for area in a.AREAS)
    value = public_query(a.AREAS[0]["query"])
    assert "delineation" in value and "five percent" not in value


def test_cancellation_between_live_check_and_plan_cannot_restart_work(tmp_path):
    app, backend = make_app(tmp_path)
    record = app.create_policy("fictional.pdf", policy_bytes())
    original = app.store.mutate
    fired = []
    def race(aid, fn):
        if fn.__name__ == "plan" and not fired:
            fired.append(True)
            original(aid, lambda r: r.update(state="cancelled"))
        return original(aid, fn)
    app.store.mutate = race
    record = confirm_all(app, record)
    assert record["state"] == "cancelled" and not record["findings"] and not backend.calls


def test_successful_initialization_rechecks_do_not_exhaust_repair_allowance(tmp_path):
    app, _ = make_app(tmp_path)
    record = app.create_policy("fictional.pdf", policy_bytes())
    for _ in range(3):
        assert app._operation(record["id"], 1, "1:1:initialize", lambda error: {"snapshot": "same"})
    saved = app.store.get(record["id"])
    assert saved["budgets"]["operations"]["1:1:initialize"]["attempts"] == 1


def test_alignment_without_selected_policy_and_unsupported_draft_impact_is_limited(tmp_path):
    app, backend = make_app(tmp_path)
    original = backend.synthesize
    def unsupported(*args, **kwargs):
        return original(*args, **kwargs) | {"verdict": "provisional_alignment", "policy_refs": [],
            "proposed_refs": [], "proposed_impact": "Draft guarantees compliance."}
    backend.synthesize = unsupported
    record = confirm_all(app, app.create_policy("fictional.pdf", policy_bytes()))
    assert record["findings"][0]["status"] == "insufficient_information"
    assert "insufficient" in record["findings"][0]["proposed_impact"].lower()


def test_balanced_findings_keep_supported_strength_and_separate_draft_uncertainty(tmp_path):
    app, backend = make_app(tmp_path)
    original = backend.synthesize
    def balanced(area, facts, passages, published, proposed, error=""):
        return original(area, facts, passages, published, proposed, error) | {
            "strength": "The policy identifies the service and its intended recipients." if passages else "",
            "strength_policy_refs": [passages[0]["id"]] if passages else [],
            "strength_published_refs": ["U1"] if passages else [], "action": "Document how recipients obtain the stated benefit.",
            "impact_kind": "uncertain", "proposed_refs": []}
    backend.synthesize = balanced
    record = confirm_all(app, app.create_policy("fictional.pdf", policy_bytes()))
    assert record["state"] == "awaiting_review"
    finding = record["findings"][1]
    assert finding["strength"] and finding["strength_support"]["published"]
    assert finding["action"] and finding["content_version"] == 2
    assert finding["proposed_limitations"]
    assert not any("Proposed-guidance" in g for g in finding["gaps"])
    assert record["findings"][0]["coverage_limitations"]


def test_unreferenced_positive_finding_is_rejected_and_pauses(tmp_path):
    app, backend = make_app(tmp_path)
    original = backend.synthesize
    backend.synthesize = lambda *args, **kwargs: original(*args, **kwargs) | {
        "strength": "The policy is strong.", "strength_policy_refs": [], "strength_published_refs": []}
    record = confirm_all(app, app.create_policy("fictional.pdf", policy_bytes()))
    assert record["state"] == "paused" and not record["findings"]


def test_readable_fact_spacing_is_not_a_substantive_policy_correction(tmp_path):
    app, _ = make_app(tmp_path)
    record = app.create_policy("fictional.pdf", policy_bytes())
    def wrapped(r):
        r["facts"][0].update(value="IT support for\nlocal operations.", original_value="IT support for\nlocal operations.")
    record = app.store.mutate(record["id"], wrapped)
    facts = [f | {"value": "IT support for local operations."} if i == 0 else f for i, f in enumerate(record["facts"])]
    record = app.confirm_facts(record["id"], 1, facts, confirmed=True)
    assert not record["facts"][0]["policy_discrepancy"]
    assert record["facts"][0]["original_value"] == "IT support for\nlocal operations."


def test_draft_alignment_without_published_comparison_support_is_uncertain(tmp_path):
    app, backend = make_app(tmp_path)
    original = backend.synthesize
    backend.synthesize = lambda *args, **kwargs: original(*args, **kwargs) | {
        "published_refs": [], "impact_kind": "alignment", "proposed_impact": "No material change is needed."}
    record = confirm_all(app, app.create_policy("fictional.pdf", policy_bytes()))
    finding = record["findings"][1]
    assert finding["impact_kind"] == "uncertain"
    assert "insufficient" in finding["proposed_impact"].lower()
    assert "published" in finding["proposed_impact"].lower()
    assert finding["proposed_limitations"] == [finding["proposed_impact"]]
