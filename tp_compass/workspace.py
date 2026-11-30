"""Native Streamlit views for the private, single-user assessment application.

The controller owns all workflow decisions. Rendering never starts assessment work;
only explicit form/button actions do. Private text is never placed in URLs or a disk cache.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import streamlit as st
from .presentation import readable, prose, unique_lines, limitations, impact_limit

AREAS = {
    1: "Accurate delineation", 2: "Benefit test", 3: "Shareholder and mixed activities",
    4: "Duplicative activities", 5: "Incidental benefits", 6: "On-call services",
    7: "Charging mechanisms", 8: "Pricing and methods", 9: "Low-value-adding services",
    10: "Documentation",
}
TABS = ["Policy & facts", "Assessment", "Research", "Review"]


@st.cache_resource(max_entries=1)
def get_application():
    """One process-only controller; patch this factory for offline UI tests."""
    from tp_compass.assessment import Application

    return Application()


def _act(action, *args, **kwargs):
    """Keep operational failures in the current view without exposing tracebacks."""
    try:
        result = action(*args, **kwargs)
    except Exception as exc:
        st.error(str(exc), title="Action needs attention")
        return None
    st.rerun()
    return result


def _locator(passage):
    if passage.get("page") is not None:
        return f"Page {passage['page']}"
    if passage.get("paragraph") is not None:
        return f"Paragraph {passage['paragraph']}"
    return str(passage.get("locator") or passage.get("id") or "Policy extract")


def _select_passage(case_id, passage_id, widget_key):
    st.session_state[f"passage_{case_id}"] = passage_id
    # Set before the policy viewer is instantiated on the next rerun.
    st.session_state[widget_key] = passage_id


def _policy_refs(record, refs, prefix, viewer_key):
    passages = {p["id"]: p for p in record.get("policy", {}).get("passages", [])}
    for index, ref in enumerate(refs or []):
        passage = passages.get(ref)
        if passage is None:
            st.caption(f"Unavailable policy reference: {ref}")
            continue
        st.button(
            f":material/article: {_locator(passage)} · {ref}",
            key=f"{prefix}_ref_{index}", type="tertiary",
            on_click=_select_passage, args=(record["id"], ref, viewer_key),
        )


def _policy_view(record, key):
    policy = record.get("policy", {})
    passages = policy.get("passages", [])
    st.subheader("Policy source")
    st.text(str(policy.get("filename", "Uploaded policy")))
    if not passages:
        st.info("No policy passages are available.")
        return
    passage_map = {p["id"]: p for p in passages}
    selected = st.selectbox(
        "Policy passage", list(passage_map), key=key,
        format_func=lambda pid: f"{_locator(passage_map[pid])} · {pid}",
    )
    passage = passage_map[selected]
    st.caption(f"Exact policy extract · {_locator(passage)}")
    st.text(passage.get("text", ""))
    path = policy.get("path") or record.get("path")
    if str(policy.get("format", "")).lower().lstrip(".") == "pdf" and path:
        page = passage.get("page")
        if isinstance(page, int) and page > 0:
            try:
                import pymupdf

                with pymupdf.open(Path(path)) as document:
                    image = document[page - 1].get_pixmap(matrix=pymupdf.Matrix(1.1, 1.1))
                    st.image(image.tobytes("png"), width="stretch",
                             alt=f"Uploaded policy, physical page {page}")
            except (OSError, ValueError, RuntimeError, IndexError):
                st.warning("The page preview is unavailable. The exact extracted text is above.")
    elif str(policy.get("format", "")).lower().lstrip(".") == "docx":
        st.caption("DOCX references use document paragraphs; physical page numbers are unavailable.")


def _citation(citation, show_excerpt=True):
    if not isinstance(citation, dict):
        st.text(str(citation))
        return
    title = str(citation.get("title") or citation.get("source_id") or "Public source")
    url = str(citation.get("url") or citation.get("source_url") or "")
    page = citation.get("pdf_page") or citation.get("page")
    if not page and citation.get("pages"):
        page = citation["pages"][0]
    parts = urlsplit(url)
    if parts.scheme in {"https", "http"} and parts.netloc:
        if page:
            url = urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, f"page={page}"))
        st.link_button(title, url, icon=":material/open_in_new:")
    else:
        st.text(title)
    metadata = [citation.get(k) for k in ("version", "authority", "status", "locator")]
    if citation.get("paragraph") and not citation.get("locator"):
        metadata.append(f"Paragraph {citation['paragraph']}")
    if page:
        metadata.append(f"PDF page {page}")
    st.caption(" · ".join(str(value) for value in metadata if value))
    excerpt = citation.get("quote") or citation.get("excerpt") or citation.get("text")
    if excerpt and show_excerpt:
        st.caption("Exact source excerpt")
        st.text(str(excerpt))
    elif show_excerpt:
        st.caption("No exact excerpt was provided for this citation.")


def _facts(application, record):
    st.subheader("Confirm the policy facts")
    st.caption("Correct the extracted values or leave them unknown. Source wording stays separate.")
    st.caption("Scroll the facts and source separately. Select a policy reference to view its passage.")
    for warning in record.get("policy", {}).get("warnings", []):
        st.caption(str(warning))
    viewer_key = f"facts_source_{record['id']}"
    confirmation_key = f"fact_confirmation_{record['id']}_{record['revision']}"
    reset_key = f"reset_{confirmation_key}"
    if st.session_state.pop(reset_key, False):
        st.session_state[confirmation_key] = False
    left, right = st.columns([1.1, 1], gap="large")
    editable = record["state"] in {"draft", "awaiting_fact_confirmation"}
    with left, st.container(height=500, key=f"fact_review_{record['id']}"):
        if editable:
            with st.form(f"facts_form_{record['id']}_{record['revision']}"):
                facts = []
                for fact in record.get("facts", []):
                    value = st.text_area(
                        str(fact.get("name", fact["id"])),
                        value=readable(fact.get("value")),
                        key=f"fact_{record['id']}_{record['revision']}_{fact['id']}",
                        placeholder="Unknown", height=80,
                    )
                    original = fact.get("original_value", fact.get("value"))
                    if " ".join(str(value).split()) != " ".join(str(original or "").split()):
                        with st.expander("Original policy statement"):
                            st.text(str(original or "Unknown"))
                    st.caption("Policy references: " + ", ".join(fact.get("policy_refs", [])))
                    facts.append({**fact, "value": value.strip() or None})
                confirmed = st.checkbox(
                    "I have checked these facts against the policy, including the unknowns.",
                    value=False, key=confirmation_key,
                )
                submitted = st.form_submit_button("Confirm facts", type="primary",
                                                  key="confirm_facts")
                save_draft = st.form_submit_button("Save draft", key="save_draft")
            if save_draft:
                st.session_state[reset_key] = True
                _act(application.save_draft, record["id"], record["revision"], facts)
            if submitted:
                if not confirmed:
                    st.error("Check the fact confirmation before continuing.")
                else:
                    _act(application.confirm_facts, record["id"], record["revision"],
                         facts, confirmed=True)
            with st.expander("Linked fact sources"):
                for fact in record.get("facts", []):
                    st.caption(str(fact.get("name", fact["id"])))
                    _policy_refs(record, fact.get("policy_refs"),
                                 f"draft_fact_{fact['id']}", viewer_key)
        else:
            for fact in record.get("facts", []):
                st.markdown(f"**{fact.get('name', fact['id'])}**")
                st.text(readable(fact.get("value")) or "Unknown")
                if fact.get("origin") in {"user_correction", "user_clarification"}:
                    st.caption("User correction." if fact["origin"] == "user_correction" else "User clarification.")
                original = str(fact.get("original_value") or "")
                if " ".join(str(fact.get("value") or "").split()) != " ".join(original.split()):
                    with st.expander("Original policy statement"):
                        st.text(original or "Unknown")
                _policy_refs(record, fact.get("policy_refs"),
                             f"fact_{fact['id']}", viewer_key)
        if record["state"] == "awaiting_clarification":
            _clarifications(application, record)
    with right, st.container(height=500, key=f"policy_review_{record['id']}"):
        _policy_view(record, viewer_key)


def _clarifications(application, record):
    st.subheader("A few points need your input")
    with st.form(f"clarifications_{record['id']}_{record['revision']}"):
        answers = {}
        for item in record.get("clarifications", []):
            area = item.get("area")
            if area:
                st.caption(f"Area {area} · {AREAS.get(area, '')}")
            answers[item["id"]] = st.text_area(
                item["question"], value=str(item.get("answer") or "Unknown"),
                key=f"clarification_{record['id']}_{record['revision']}_{item['id']}",
                help="Use Unknown when the information is unavailable.",
            ).strip() or "Unknown"
        submitted = st.form_submit_button("Continue and start assessment", type="primary",
                                          key="continue_assessment")
    if submitted:
        _act(application.answer_clarifications, record["id"], record["revision"], answers)


@st.fragment(run_every="2s")
def _progress(application, case_id):
    record = application.store.get(case_id)
    progress = record.get("progress", {})
    previous = st.session_state.get(f"observed_state_{case_id}")
    st.session_state[f"observed_state_{case_id}"] = record["state"]
    if previous == "researching" and record["state"] != previous:
        st.rerun()
    completed = int(progress.get("completed", len(record.get("findings", []))))
    st.progress(min(max(completed / 10, 0), 1),
                text=progress.get("message") or f"{completed} of 10 areas assessed")
    budget = record.get("budgets", {})
    metrics = st.columns(4)
    metrics[0].metric("Areas assessed", f"{completed}/10")
    metrics[1].metric("Search attempts", f"{budget.get('searches', 0)}/30")
    passes = budget.get("area_passes", {})
    current = progress.get("area")
    pass_count = passes.get(str(current), passes.get(current, 0)) if isinstance(passes, dict) else 0
    metrics[2].metric("Current area / pass", f"{current or '—'} / {pass_count}")
    elapsed = "—"
    started = record.get("started_at") or record.get("created_at")
    if started:
        try:
            dt = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            elapsed = f"{max(0, int((datetime.now(timezone.utc) - dt).total_seconds())) // 60} min"
        except ValueError:
            pass
    metrics[3].metric("Elapsed since creation", elapsed)
    st.caption("Local CPU work can take several minutes. Earlier public research averaged "
               "48.7 seconds per question (maximum 101.9 seconds); this is not an assessment ETA.")
    if record.get("error"):
        st.error(str(record["error"]), title="Assessment needs attention")


def _controls(application, record):
    state, case_id = record["state"], record["id"]
    with st.container(horizontal=True):
        if state == "researching":
            if st.button("Pause", icon=":material/pause:", key="pause"):
                _act(application.pause, case_id)
        elif state == "paused":
            if st.button("Resume", icon=":material/play_arrow:", key="resume"):
                _act(application.resume, case_id)
        if state in {"researching", "paused", "error"}:
            if st.button("Cancel assessment", icon=":material/stop:", key="cancel"):
                _act(application.cancel, case_id)
    st.caption("Policy copies, saved drafts and workflow checkpoints are kept in your private "
               "local store. Save or confirm fact edits before leaving the workspace.")


def _source_key(citation):
    return citation.get("id") or ":".join(str(citation.get(k, "")) for k in ("source_id", "version", "paragraph"))


def _select_evidence(case_id, kind, identifier):
    st.session_state[f"evidence_{case_id}"] = {"kind": kind, "id": identifier}
    if kind == "policy":
        st.session_state[f"assessment_source_{case_id}"] = identifier


def _close_evidence(case_id):
    st.session_state.pop(f"evidence_{case_id}", None)


def _compact_sources(record, finding, proposed=False):
    area = finding["area"]
    if not proposed:
        refs = list(dict.fromkeys(finding.get("policy_refs", []) + finding.get("strength_support", {}).get("policy_refs", [])))
        passages = {p["id"]: p for p in record.get("policy", {}).get("passages", [])}
        for index, ref in enumerate(refs):
            if ref in passages:
                st.button(f"Policy: {_locator(passages[ref])}", key=f"area_{area}_ref_{index}",
                          type="tertiary", on_click=_select_evidence, args=(record["id"], "policy", ref))
    sources = finding.get("proposed", []) if proposed else finding.get("published", []) + finding.get("strength_support", {}).get("published", [])
    unique = {_source_key(c): c for c in sources}
    for index, (identifier, citation) in enumerate(unique.items()):
        label = "Draft" if proposed else "OECD"
        version = str(citation.get("version", ""))[:4]
        st.button(f"{label} {version}, paragraph {citation.get('paragraph', 'reference')}",
                  key=f"area_{area}_{'draft' if proposed else 'pub'}_{index}", type="tertiary",
                  on_click=_select_evidence, args=(record["id"], "public", identifier))


def _evidence_panel(record):
    selection = st.session_state.get(f"evidence_{record['id']}")
    if not selection:
        return
    with st.container(border=True):
        st.subheader("Evidence")
        st.button("Close evidence", key=f"close_evidence_{record['id']}", type="tertiary",
                  on_click=_close_evidence, args=(record["id"],))
        if selection["kind"] == "policy":
            _policy_view(record, f"assessment_source_{record['id']}")
        else:
            citations = [c for f in record.get("findings", []) for c in
                         f.get("published", []) + f.get("proposed", []) + f.get("strength_support", {}).get("published", [])]
            source = next((c for c in citations if _source_key(c) == selection["id"]), None)
            if source:
                _citation(source)
            else:
                st.info("This reference is unavailable in the current revision.")


def _proposed(record, finding, proposed_limits):
    if not (finding.get("proposed") or finding.get("proposed_impact") or proposed_limits):
        return
    section = st.expander("Proposed-guidance impact", key=f"draft_open_{record['id']}_{finding['area']}", on_change="rerun")
    if section.open:
        with section:
            st.caption("Consultation draft. Not adopted guidance.")
            incomplete = impact_limit(finding.get("policy_refs"), finding.get("published"), finding.get("proposed"))
            if incomplete:
                st.text(incomplete)
            else:
                kinds = {"alignment": "Alignment with published guidance", "clarification": "Clarification",
                         "new_illustration": "New illustration", "potential_change": "Potential change", "uncertain": "Uncertain impact"}
                st.caption(kinds.get(finding.get("impact_kind"), "Impact requires review"))
                for line in unique_lines([finding.get("proposed_impact", ""), *proposed_limits]):
                    st.text(line)
            with st.container(horizontal=True, gap="small"):
                _compact_sources(record, finding, proposed=True)


def _finding(record, finding):
    if finding.get("strength"):
        st.caption("What works well")
        st.text(prose(finding["strength"]))
    st.caption("Finding")
    st.text(prose(finding.get("reason") or "This area needs further evidence."))
    if finding["area"] == 3:
        for key, label in (("shareholder", "Shareholder activities"), ("mixed", "Mixed activities")):
            st.markdown(f"**{label}**")
            st.text(prose(finding.get("subchecks", {}).get(key) or "Not established from the available evidence."))
    if finding.get("action"):
        st.caption("Recommended action")
        st.text(prose(finding["action"]))
    gaps, scope, proposed_limits = limitations(finding)
    if gaps:
        section = st.expander(f"Information needed ({len(gaps)})", key=f"gaps_open_{record['id']}_{finding['area']}", on_change="rerun")
        if section.open:
            with section:
                for gap in gaps:
                    st.text(gap)
    if scope:
        st.caption("Additional research coverage is needed for this area; see assessment scope.")
    with st.container(horizontal=True, gap="small"):
        _compact_sources(record, finding)
    _proposed(record, finding, proposed_limits)


def _assessment(record):
    st.subheader("Policy assessment")
    st.caption("Published guidance is the assessment basis. Findings remain subject to human review.")
    findings = {int(f["area"]): f for f in record.get("findings", [])}
    if any(f.get("content_version", 1) < 2 for f in findings.values()):
        st.info("These saved findings predate strengths and actions. Create a new revision to regenerate them; the saved assessment is preserved.")
    scope = unique_lines([line for f in findings.values() for line in limitations(f)[1]])
    if scope:
        with st.expander("Assessment scope"):
            for line in scope:
                st.text(line)
    selected = st.session_state.get(f"evidence_{record['id']}")
    columns = st.columns([1.7, 1], gap="large") if selected else [st.container()]
    labels = {"insufficient_information": "Evidence incomplete", "insufficient_evidence": "Evidence incomplete",
              "potential_gap": "Needs attention", "provisional_alignment": "Provisionally aligned", "not_applicable": "Not applicable"}
    with columns[0]:
        for area, title in AREAS.items():
            finding = findings.get(area)
            status = labels.get(finding.get("status"), "Draft") if finding else "Pending"
            heading = f"{area:02d}. {title}"
            if status != "Evidence incomplete":
                heading += f" | {status}"
            section = st.expander(heading, key=f"area_open_{record['id']}_{area}", on_change="rerun")
            if section.open:
                with section:
                    if finding:
                        if status == "Evidence incomplete":
                            st.caption("Evidence incomplete. Review the specific limitations below.")
                        _finding(record, finding)
                    else:
                        st.text("This area has not yet been assessed.")
    if selected:
        with columns[1]:
            _evidence_panel(record)


def _research(application):
    st.subheader("Research the public guidance")
    st.caption("Questions stay local. Only finite generic public research phrases are used for "
               "cloud retrieval. No policy content or policy embeddings are sent to Pinecone.")
    with st.form("research_form"):
        question = st.text_area("Research question", key="research_question", max_chars=4000,
                                placeholder="Ask about intra-group services guidance")
        scope = st.segmented_control("Source scope", ["published", "draft", "both"],
                                     default="both", required=True, key="research_scope")
        submitted = st.form_submit_button("Research", type="primary", key="run_research")
    if submitted:
        if not question.strip():
            st.error("Enter a research question.")
        elif scope not in {"published", "draft", "both"}:
            st.error("Select published guidance, draft guidance or both.")
        else:
            try:
                with st.spinner("Searching public guidance and checking exact excerpts…",
                                show_time=True):
                    st.session_state["research_answer"] = application.research(question, scope)
            except Exception as exc:
                st.error(str(exc), title="Research needs attention")
    answer = st.session_state.get("research_answer")
    if answer:
        st.badge(str(answer.get("status", "Research result")).replace("_", " "))
        if answer.get("reason"):
            st.text(str(answer["reason"]))
        coverage = answer.get("coverage")
        if isinstance(coverage, dict):
            if coverage.get("comparison_incomplete"):
                st.warning("This comparison does not cite both guidance editions.")
            missing = coverage.get("missing_cited_primary_units", [])
            if missing:
                st.warning("Primary provisions remain uncited: " + "; ".join(
                    f"{unit[0]} · {unit[1]}" for unit in missing))
            st.caption("Primary-source coverage checks are not exhaustive legal coverage. "
                       "Human verification is required.")
        for index, claim in enumerate(answer.get("claims", [])):
            if claim.get("quote"):
                st.caption("Exact source excerpt")
                st.text(str(claim["quote"]))
            if claim.get("interpretation"):
                st.caption("Model interpretation")
                st.text(str(claim["interpretation"]))
            citations = answer.get("citations", [])
            if index < len(citations):
                _citation(citations[index], show_excerpt=False)


def _review(application, record):
    context = f"{record['id']}_{record['revision']}"
    st.subheader(f"Review revision {record['revision']}")
    st.caption("Check the findings, exact evidence, information gaps and proposed-guidance impacts "
               "before approving this revision.")
    approval = record.get("approval")
    if record["state"] == "approved" and approval:
        st.success(f"Revision {record['revision']} was explicitly approved.")
    elif record["state"] == "awaiting_review":
        with st.form(f"approval_{record['id']}_{record['revision']}"):
            confirmed = st.checkbox(
                f"I have reviewed and approve assessment revision {record['revision']}.",
                value=False, key=f"approve_confirmation_{record['id']}_{record['revision']}",
            )
            submit = st.form_submit_button("Approve this revision", type="primary",
                                            key="approve_revision")
        if submit:
            if not confirmed:
                st.error("Explicitly confirm your review before approving this revision.")
            else:
                _act(application.approve, record["id"], record["revision"], confirmed=True)
    else:
        st.info("Final approval becomes available after the assessment reaches human review.")
    with st.expander("Revise the assessment"):
        with st.form(f"revise_{record['id']}_{record['revision']}"):
            reason = st.text_area("Reason for revision", key=f"revision_reason_{context}")
            st.caption("A new revision returns to fact confirmation and invalidates approval. "
                       "Consumed research budgets remain recorded.")
            submitted = st.form_submit_button("Create revision", key="create_revision")
        if submitted:
            if not reason.strip():
                st.error("Enter the reason for the new revision.")
            else:
                _act(application.revise, record["id"], reason.strip())
    with st.expander("Calculate a service charge"):
        with st.form(f"calculation_{record['id']}_{record['revision']}"):
            cost = st.text_input("Cost base", placeholder="Enter an amount",
                                 key=f"cost_base_{context}")
            allocation = st.text_input("Allocation percentage", placeholder="Enter a percentage",
                                       key=f"allocation_percent_{context}")
            markup = st.text_input("Markup percentage", placeholder="Enter a percentage",
                                   key=f"markup_percent_{context}")
            currency = st.text_input("Currency", placeholder="e.g. EUR", key=f"currency_{context}")
            confirmed = st.checkbox("I confirm these calculation inputs.",
                                    key=f"calc_confirmed_{context}")
            calculate = st.form_submit_button("Calculate", key="calculate")
        if calculate:
            if not confirmed or not all(v.strip() for v in (cost, allocation, markup, currency)):
                st.error("Enter every input and confirm it. Zero is accepted only when entered.")
            else:
                try:
                    result = application.calculate(
                        record["id"], cost_base=cost, allocation_percent=allocation,
                        markup_percent=markup, currency=currency, confirmed=True,
                    )
                    st.session_state[f"calculation_{context}"] = result
                except Exception as exc:
                    st.error(str(exc))
        result = st.session_state.get(f"calculation_{context}")
        if result:
            st.metric("Calculated service charge", f"{result.get('currency', '')} "
                      f"{result.get('result', result.get('charge', ''))}")
            if result.get("formula"):
                st.caption(str(result["formula"]))
            if result.get("warning"):
                st.warning(str(result["warning"]))
    with st.expander("Local activity"):
        for event in record.get("events", [])[-30:]:
            if isinstance(event, dict):
                when = event.get("time", event.get("at", event.get("timestamp", "")))
                kind = event.get("kind", event.get("type", event.get("event", "")))
                details = event.get("operation", "")
                if event.get("attempt") is not None:
                    details += f" · attempt {event['attempt']}"
                st.text(f"{when} · {kind} · {details}")
                if event.get("message"):
                    st.text(str(event["message"]))
            else:
                st.text(str(event))


def _sidebar(application):
    with st.sidebar:
        st.title(":material/explore: TP Compass")
        st.caption("INTRA-GROUP SERVICES")
        st.divider()
        records = application.store.list()
        by_id = {r["id"]: r for r in records}
        options = [None, *by_id]
        active = st.session_state.get("active_case")
        if active not in options:
            st.session_state["active_case"] = None
        chosen = st.selectbox(
            "Your assessments", options, key="active_case",
            format_func=lambda value: "New assessment" if value is None else
            f"{by_id[value].get('policy', {}).get('filename', value)} · "
            f"r{by_id[value].get('revision', 1)}",
        )
        with st.expander("Import a policy", expanded=chosen is None):
            with st.form("upload_policy", clear_on_submit=True):
                upload = st.file_uploader("English policy · PDF or DOCX", type=["pdf", "docx"],
                                          key="policy_upload", max_upload_size=10)
                st.caption("Text documents only · up to 10 MB · kept in your private local store")
                submitted = st.form_submit_button("Import policy", type="primary", key="import")
            if submitted:
                if upload is None:
                    st.error("Choose an English PDF or DOCX policy.")
                else:
                    try:
                        record = application.create_policy(upload.name, upload.getvalue())
                        st.session_state["pending_case"] = record["id"]
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc), title="Policy import needs attention")
        st.divider()
        st.caption(":material/lock: Single-user · localhost")
        st.caption("Private policies and facts stay local. Public guidance retrieval uses Pinecone. "
                   "Generation uses local Qwen.")
        if chosen:
            with st.expander("Delete local assessment"):
                st.caption("Removes the app-managed policy copy, assessment and checkpoints. "
                           "Your original document and public sources are preserved.")
                confirmed = st.checkbox("Permanently delete this local assessment",
                                         key=f"delete_confirmation_{chosen}")
                if st.button("Delete assessment", disabled=not confirmed,
                             icon=":material/delete:", key="delete"):
                    try:
                        application.delete(chosen, confirmed=True)
                        for key in list(st.session_state):
                            if chosen in str(key) or str(key).startswith(("fact_", "clarification_")):
                                del st.session_state[key]
                        st.session_state.pop("research_answer", None)
                        st.session_state["pending_case"] = None
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
    return chosen


def main(application=None):
    st.set_page_config(page_title="TP Compass", page_icon=":material/explore:",
                       layout="wide", initial_sidebar_state="expanded")
    if "pending_case" in st.session_state:
        st.session_state["active_case"] = st.session_state.pop("pending_case")
    application = application if application is not None else get_application()
    case_id = _sidebar(application)
    st.title("Policy assessment workspace")
    st.caption("Published guidance, policy evidence and professional review in one place.")
    if not case_id:
        with st.container(border=True):
            st.subheader("Start with your policy")
            st.markdown("Import an English PDF or DOCX in the sidebar. Check the extracted facts, "
                        "resolve missing information, then review the ten-area assessment.")
            st.caption("Existing assessments remain available in the case chooser.")
        _research(application)
        return
    record = application.store.get(case_id)
    with st.container(horizontal=True):
        st.badge(str(record["state"]).replace("_", " "))
        if record.get("verification_simulated_inputs"):
            st.warning("Fictional verification record: earlier fact/clarification actions were simulated for testing. "
                       "Review all facts, gaps and findings yourself; the current revision's approval status is shown separately.")
        st.caption(f"Revision {record['revision']}")
        st.text(str(record.get("policy", {}).get("filename", "")))
    _controls(application, record)
    if record["state"] in {"researching", "paused", "error"}:
        _progress(application, case_id)
    else:
        st.caption(f"{len(record.get('findings', []))} of 10 areas assessed.")
    tab_key = f"workspace_tabs_{case_id}"
    if st.session_state.get(tab_key) not in (None, *TABS):
        st.session_state[tab_key] = "Assessment"
    panels = st.tabs(TABS, key=f"workspace_tabs_{case_id}", on_change="rerun")
    handlers = [lambda: _facts(application, record), lambda: _assessment(record),
                lambda: _research(application),
                lambda: _review(application, record)]
    for panel, handler in zip(panels, handlers):
        if panel.open:
            with panel:
                handler()
