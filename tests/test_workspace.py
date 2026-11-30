"""Offline interaction checks for the actual Streamlit entry point."""

from copy import deepcopy
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tp_compass import workspace


def test_private_policy_and_model_gaps_are_plain_text(monkeypatch):
    payload = "![private](https://example.invalid/policy-fragment)"
    application = FakeApplication()
    application.store.record["facts"][0]["original_value"] = payload
    application.store.record["policy"]["filename"] = payload + ".docx"
    monkeypatch.setattr(workspace, "get_application", lambda: application)
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20)
    at.session_state["active_case"] = "offline-case"
    at.run()
    assert any(payload in str(item.value) for item in at.text)
    assert not any(payload in str(item.value) for item in at.caption)


class FakeStore:
    def __init__(self, record):
        self.record = record
        self.deleted = False

    def list(self):
        return [] if self.deleted else [deepcopy(self.record)]

    def get(self, case_id):
        assert case_id == self.record["id"] and not self.deleted
        return deepcopy(self.record)

    def delete(self, case_id, *, confirmed):
        assert case_id == self.record["id"] and confirmed
        self.deleted = True


class FakeApplication:
    def __init__(self, state="awaiting_fact_confirmation"):
        self.store = FakeStore({
            "id": "offline-case", "revision": 1, "state": state,
            "policy": {"filename": "sample.docx", "format": "docx", "passages": [
                {"id": "p1", "text": "First synthetic paragraph.", "paragraph": 1,
                 "locator": "Paragraph 1", "page": None},
                {"id": "p2", "text": "Second synthetic paragraph.", "paragraph": 2,
                 "locator": "Paragraph 2", "page": None},
            ]},
            "facts": [{"id": "f1", "name": "Service description", "value": "Extracted value",
                       "original_value": "Extracted value", "policy_refs": ["p1"],
                       "confirmed": False, "origin": "policy"}],
            "clarifications": [{"id": "q1", "area": 2, "question": "Is a benefit documented?",
                                "answer": None, "answered": False}],
            "findings": [], "events": [], "approval": None,
            "budgets": {"searches": 0, "area_passes": {}, "operations": 0},
            "progress": {"completed": 0, "total": 10},
        })
        self.calls = []

    def confirm_facts(self, case_id, revision, facts, *, confirmed):
        self.calls.append(("confirm_facts", case_id, revision, facts, confirmed))
        self.store.record["facts"] = facts
        self.store.record["state"] = "awaiting_clarification"

    def save_draft(self, case_id, revision, facts):
        self.calls.append(("save_draft", case_id, revision, facts))
        self.store.record["facts"] = facts

    def delete(self, case_id, *, confirmed):
        self.calls.append(("delete", case_id, confirmed))
        self.store.delete(case_id, confirmed=confirmed)

    def answer_clarifications(self, case_id, revision, answers):
        self.calls.append(("answer_clarifications", case_id, revision, answers))
        self.store.record["state"] = "researching"

    def approve(self, case_id, revision, *, confirmed):
        self.calls.append(("approve", case_id, revision, confirmed))
        self.store.record.update(state="approved", approval={"revision": revision})

    def pause(self, case_id):
        self.calls.append(("pause", case_id))
        self.store.record["state"] = "paused"

    def resume(self, case_id):
        self.calls.append(("resume", case_id))
        self.store.record["state"] = "researching"

    def cancel(self, case_id):
        self.calls.append(("cancel", case_id))
        self.store.record["state"] = "cancelled"

    def calculate(self, case_id, **kwargs):
        self.calls.append(("calculate", case_id, kwargs))
        return {"charge": "110.00", "currency": kwargs["currency"]}

    def research(self, question, scope):
        self.calls.append(("research", question, scope))
        return {"status": "insufficient", "reason": "No verified source covers this request.",
                "claims": [], "citations": []}


@pytest.fixture
def open_app(monkeypatch):
    def create(state="awaiting_fact_confirmation", *, selected=True):
        application = FakeApplication(state)
        monkeypatch.setattr(workspace, "get_application", lambda: application)
        app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=15)
        if selected:
            app.session_state["active_case"] = "offline-case"
        app.run()
        assert not app.exception
        return app, application
    return create


def _tab(app, title):
    app.session_state["workspace_tabs_offline-case"] = title
    app.run()
    assert not app.exception


def test_startup_does_not_start_or_confirm_anything(open_app):
    app, application = open_app(selected=False)
    assert app.title[0].value == "Policy assessment workspace"
    assert not application.calls
    assert not app.checkbox
    assert app.file_uploader(key="policy_upload").proto.max_upload_size_mb == 10


def test_real_upload_stops_at_linked_fact_confirmation(tmp_path, monkeypatch):
    import pymupdf
    from tp_compass.assessment import Application
    from tp_compass.private_store import Store

    application = Application(Store(tmp_path / "private", verify_acl=False),
                              backend_factory=lambda: pytest.fail("Research before fact confirmation"))
    monkeypatch.setattr(workspace, "get_application", lambda: application)
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((50, 60), "FICTIONAL policy. Services: IT support. Provider: Alpha.")
    content = document.tobytes()
    document.close()
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20)
    app.run()
    app.file_uploader(key="policy_upload").upload("FICTIONAL-upload-test.pdf", content)
    app.button(key="import").click().run()
    assert not app.exception
    record = application.store.list()[0]
    assert record["state"] == "awaiting_fact_confirmation"
    assert record["policy"]["passages"][0]["page"] == 1
    assert Path(record["policy"]["path"]).read_bytes() == content
    assert not app.checkbox(key=f"fact_confirmation_{record['id']}_1").value
    assert record["facts"][0]["policy_refs"]
    assert not application.jobs and record["approval"] is None


def test_fact_confirmation_requires_explicit_check_and_retains_unknown(open_app):
    app, application = open_app()
    assert not app.checkbox(key="fact_confirmation_offline-case_1").value
    app.button(key="confirm_facts").click().run()
    assert not application.calls
    assert "confirmation" in app.error[0].value
    app.text_area(key="fact_offline-case_1_f1").set_value("")
    app.checkbox(key="fact_confirmation_offline-case_1").check()
    app.button(key="confirm_facts").click().run()
    assert not app.exception
    call = application.calls[0]
    assert call[:3] == ("confirm_facts", "offline-case", 1)
    assert call[3][0]["value"] is None
    assert call[3][0]["original_value"] == "Extracted value"
    assert call[4] is True
    assert application.store.record["state"] == "awaiting_clarification"
    assert len(application.calls) == 1
    app.button(key="continue_assessment").click().run()
    assert application.calls[1] == ("answer_clarifications", "offline-case", 1, {"q1": "Unknown"})


def test_current_revision_review_never_approves_automatically(open_app):
    app, application = open_app("awaiting_review")
    application.store.record["events"] = [{"kind": "tool_attempt", "time": "2026-11-29T14:00:00Z",
                                          "operation": "1:2:search_published_guidance", "attempt": 1}]
    _tab(app, "Review")
    assert not application.calls
    assert any("tool_attempt" in str(item.value) and "search_published_guidance" in str(item.value)
               for item in app.text)
    app.button(key="approve_revision").click().run()
    assert not application.calls
    assert "Explicitly confirm" in app.error[0].value
    app.checkbox(key="approve_confirmation_offline-case_1").check()
    app.button(key="approve_revision").click().run()
    assert application.calls == [("approve", "offline-case", 1, True)]
    assert not app.exception
    assert "explicitly approved" in app.success[0].value


def test_save_draft_preserves_human_gate_without_starting_work(open_app):
    app, application = open_app()
    app.text_area(key="fact_offline-case_1_f1").set_value("User correction")
    app.checkbox(key="fact_confirmation_offline-case_1").check()
    app.button(key="save_draft").click().run()
    assert not app.exception
    assert application.calls[0][:3] == ("save_draft", "offline-case", 1)
    assert application.store.record["facts"][0]["value"] == "User correction"
    assert not application.store.record["facts"][0]["confirmed"]
    assert application.store.record["state"] == "awaiting_fact_confirmation"
    assert not app.checkbox(key="fact_confirmation_offline-case_1").value


@pytest.mark.parametrize("state", ["awaiting_fact_confirmation", "awaiting_review"])
def test_long_fact_review_keeps_source_in_separate_scroll_pane(open_app, state):
    app, application = open_app(state)
    application.store.record["facts"] = [
        {**application.store.record["facts"][0], "id": f"f{index}",
         "name": f"Synthetic fact {index}", "policy_refs": ["p2"]}
        for index in range(13)
    ]
    app.run()
    panes = {node.key: node for node in app.get("container") if node.key}
    assert {"fact_review_offline-case", "policy_review_offline-case"} <= panes.keys()
    facts = panes["fact_review_offline-case"]
    source = panes["policy_review_offline-case"]
    assert 0 < facts.proto.height_config.pixel_height <= 500
    assert source.proto.height_config.pixel_height == facts.proto.height_config.pixel_height
    assert not facts.selectbox and source.selectbox[0].value == "p1"
    if state == "awaiting_fact_confirmation":
        key = "draft_fact_f12_ref_0"
        assert len(facts.text_area) == 13
    else:
        key = "fact_f12_ref_0"
        assert any("Synthetic fact 12" in text.value for text in facts.markdown)
    assert facts.button(key=key)
    app.button(key=key).click().run()
    assert not app.exception
    assert app.selectbox(key="facts_source_offline-case").value == "p2"
    assert any(text.value == "Second synthetic paragraph." for text in app.text)
    assert not application.calls and application.store.record["approval"] is None


def test_calculator_has_no_assumed_markup_currency_or_missing_zero(open_app):
    app, application = open_app("awaiting_review")
    _tab(app, "Review")
    assert app.text_input(key="markup_percent_offline-case_1").value == ""
    assert app.text_input(key="currency_offline-case_1").value == ""
    app.checkbox(key="calc_confirmed_offline-case_1").check()
    app.button(key="calculate").click().run()
    assert not application.calls
    assert any("Enter every input" in error.value for error in app.error)
    for key, value in {"cost_base": "100", "allocation_percent": "100",
                       "markup_percent": "0", "currency": "EUR"}.items():
        app.text_input(key=f"{key}_offline-case_1").set_value(value)
    app.checkbox(key="calc_confirmed_offline-case_1").check()
    app.button(key="calculate").click().run()
    assert application.calls[0][0] == "calculate"
    assert application.calls[0][2]["markup_percent"] == "0"
    assert not app.exception


def test_assessment_preserves_ten_areas_and_both_area_three_checks(open_app):
    app, application = open_app("awaiting_review")
    application.store.record["findings"] = [{
        "area": 3, "status": "insufficient_evidence", "reason": "Evidence is incomplete.",
        "policy_refs": ["p2"], "published": [], "gaps": ["Allocation details missing"],
        "professional_judgment": "Confirm treatment with the tax manager.",
        "subchecks": {"shareholder": "Requires review", "mixed": "Unknown split"},
    }]
    app.session_state["area_open_offline-case_3"] = True
    app.session_state["gaps_open_offline-case_3"] = True
    _tab(app, "Assessment")
    assert len([e for e in app.expander if str(e.key).startswith("area_open_")]) == 10
    text = " ".join(element.value for element in app.markdown)
    assert "Shareholder activities" in text and "Mixed activities" in text
    assert any("Allocation details missing" in text.value for text in app.text)
    app.button(key="area_3_ref_0").click().run()
    assert app.selectbox(key="assessment_source_offline-case").value == "p2"
    assert any("physical page numbers are unavailable" in caption.value for caption in app.caption)
    assert not app.exception


def test_research_runs_only_on_submit_and_draft_is_separate(open_app):
    app, application = open_app("awaiting_review")
    application.store.record["findings"] = [minimal_finding()]
    app.session_state["area_open_offline-case_2"] = True
    app.session_state["draft_open_offline-case_2"] = True
    _tab(app, "Assessment")
    assert any("not adopted" in caption.value.lower() for caption in app.caption)
    _tab(app, "Research")
    assert not application.calls
    app.text_area(key="research_question").set_value("Unsupported topic")
    app.button(key="run_research").click().run()
    assert application.calls == [("research", "Unsupported topic", "both")]
    assert not app.exception


def test_pause_resume_cancel_and_explicit_local_delete(open_app):
    app, application = open_app("researching")
    app.button(key="pause").click().run()
    assert application.store.record["state"] == "paused"
    app.button(key="resume").click().run()
    assert application.store.record["state"] == "researching"
    app.button(key="cancel").click().run()
    assert application.store.record["state"] == "cancelled"
    assert app.button(key="delete").disabled
    app.checkbox(key="delete_confirmation_offline-case").check().run()
    app.button(key="delete").click().run()
    assert not app.exception
    assert application.store.deleted
    assert application.calls[-1] == ("delete", "offline-case", True)
    assert app.selectbox(key="active_case").value is None


def minimal_finding():
    source = {"id": "public-benefit", "source_id": "oecd-ch7-published-2022", "title": "OECD guidance",
              "version": "2022-01-20", "status": "published_guidance", "paragraph": "7.6", "pages": [316],
              "url": "https://www.oecd.org/test.pdf", "text": "PUBLIC FULL EXCERPT remains available only when requested."}
    return {"area": 2, "status": "insufficient_information", "content_version": 2,
            "strength": "The policy names the intended beneficiaries.",
            "reason": "Recipient-level benefit evidence remains undocumented.",
            "action": "Record the expected benefit for each recipient.", "policy_refs": ["p2"],
            "strength_support": {"policy_refs": ["p2"], "published": [source]}, "published": [source],
            "gaps": ["Benefit evidence missing", "Benefit evidence missing."], "proposed": [],
            "proposed_impact": "No supported impact established.", "impact_kind": "uncertain",
            "proposed_limitations": ["Draft support is incomplete."], "coverage_limitations": []}


def test_unified_area_disclosures_show_balanced_finding_and_compact_evidence(open_app):
    app, application = open_app("awaiting_review")
    application.store.record["findings"] = [minimal_finding()]
    app.session_state["area_open_offline-case_2"] = True
    _tab(app, "Assessment")
    assert not any(s.key == "area_offline-case" for s in app.selectbox)
    assert len([e for e in app.expander if str(e.key).startswith("area_open_")]) == 10
    assert any("names the intended beneficiaries" in t.value for t in app.text)
    assert not any("PUBLIC FULL EXCERPT" in t.value for t in app.text)
    assert not any(w.value == "Information or evidence gap" for w in app.warning)
    assert not any(t.label == "Proposed guidance" for t in app.tabs)
    app.button(key="area_2_pub_0").click().run()
    assert not app.exception
    assert any("PUBLIC FULL EXCERPT" in t.value for t in app.text)
    assert app.button(key="close_evidence_offline-case")


def test_readonly_fact_copy_flows_and_does_not_repeat_identical_original(open_app):
    app, application = open_app("awaiting_review")
    application.store.record["facts"][0].update(value="One sentence\ncontinues here.", original_value="One sentence\ncontinues here.")
    app.run()
    assert sum(t.value == "One sentence continues here." for t in app.text) == 1
    assert not any(t.value == "One sentence\ncontinues here." for t in app.text)


def test_legacy_assessment_display_never_enriches_or_writes_saved_record(open_app):
    app, application = open_app("awaiting_review")
    old = minimal_finding()
    for key in ("strength", "strength_support", "action", "content_version"):
        old.pop(key, None)
    application.store.record["findings"] = [old]
    before = deepcopy(application.store.record)
    app.session_state["area_open_offline-case_2"] = True
    _tab(app, "Assessment")
    assert application.store.record == before and not application.calls
    assert any("new revision" in i.value.lower() for i in app.info)


def test_draft_only_alignment_is_not_displayed_as_no_change_or_duplicate_gaps(open_app):
    app, application = open_app("awaiting_review")
    finding = minimal_finding()
    source = deepcopy(finding["published"][0])
    source.update(id="draft-benefit", status="consultation_draft", version="2026-consultation")
    finding.update(published=[], proposed=[source], impact_kind="alignment", proposed_impact="No material change is needed.")
    finding["strength_support"]["published"] = []
    application.store.record["findings"] = [finding]
    app.session_state["area_open_offline-case_2"] = True
    app.session_state["draft_open_offline-case_2"] = True
    _tab(app, "Assessment")
    assert not any("no material change" in t.value.lower() for t in app.text)
    assert sum("insufficient comparison evidence" in t.value.lower() for t in app.text) == 1
