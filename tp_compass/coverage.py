"""Explicit primary-evidence coverage, separate from quotation provenance."""
import re

from .chapter_vii import PUBLISHED, DRAFT

# Reviewed native locations in the active frozen Chapter VII editions; these are
# implementation coverage anchors, not human-verified legal/golden answers.
ANCHORS = {
    "delineation": (("7.1", "7.5"), ("7.5", "7.6")),
    "benefit": (("7.6",), ("7.13",)),
    "shareholder": (("7.9", "7.10"), ("7.24", "7.29", "7.30")),
    "duplication": (("7.11",), ("7.32", "7.33")),
    "incidental": (("7.12", "7.13"), ("7.35", "7.36")),
    "on_call": (("7.16", "7.17", "7.18"), ("7.37", "7.38")),
    "charging": (("7.21", "7.23", "7.25"), ("7.43", "7.45", "7.47")),
    "allocation": (("7.59", "7.60"), ("7.90", "7.91")),
    "methods": (("7.31", "7.32"), ("7.52", "7.53")),
    "low_value": (("7.45", "7.47"), ("7.76", "7.78")),
    "markup": (("7.61",), ("7.92",)),
    "documentation": (("7.64",), ("7.71", "7.72", "7.73")),
}


def profile(question):
    q = question.lower()
    if re.search(r"on.call|stand.by|availability", q):
        return "on_call"
    if "allocat" in q and re.search(r"low.value|simplified", q):
        return "allocation"
    if re.search(r"direct.charge|indirect.charge|charging mechanism", q):
        return "charging"
    if "duplicat" in q:
        return "duplication"
    if re.search(r"shareholder|mixed activit", q):
        return "shareholder"
    if re.search(r"incidental|passive association|group membership", q):
        return "incidental"
    if re.search(r"low.value|simplified", q) and re.search(r"qualif|defin|exclud|what", q):
        return "low_value"
    if "benefit" in q:
        return "benefit"
    if "delineat" in q:
        return "delineation"
    if re.search(r"documentation|documentary", q) and not re.search(r"7\.\d|\bexample\b", q):
        return "documentation"
    if re.search(r"pricing method|transfer pricing methods|cost.plus|\bcup\b|net margin", q):
        return "methods"
    if re.search(r"five percent|5\s*%|mark.up", q):
        return "markup"
    return None


def primary_passages(question, chunks, scope):
    key = profile(question)
    if not key:
        return []
    published, draft = ANCHORS[key]
    return [c for c in chunks if (scope in ("published", "both") and c.source_id == PUBLISHED.id and c.paragraph in published)
            or (scope in ("draft", "both") and c.source_id == DRAFT.id and c.paragraph in draft)]


def is_comparison(question, scope):
    return scope == "both" and bool(re.search(r"compar|difference|versus|\bvs\b", question, re.I))


def enforce_answer(question, scope, answer, chunks):
    required = {(c.source_id, c.paragraph) for c in primary_passages(question, chunks, scope)}
    cited = {(c["source_id"], c["paragraph"]) for c in answer.get("citations", [])}
    missing = sorted(required - cited)
    editions = {c["status"] for c in answer.get("citations", [])}
    comparison_incomplete = is_comparison(question, scope) and editions != {"published_guidance", "consultation_draft"}
    answer["coverage"] = {"profile": profile(question), "required_primary_units": sorted(required),
        "missing_cited_primary_units": missing, "comparison_incomplete": comparison_incomplete,
        "human_verification": "required", "scope": "Primary anchors only; not exhaustive legal coverage"}
    if answer.get("status") == "supported" and (missing or comparison_incomplete):
        answer["status"] = "partial"
        answer["reason"] = ("Incomplete evidence/answer coverage: " +
            ("both editions are not cited. " if comparison_incomplete else "some primary supporting provisions are not cited. ") +
            "The validated excerpts below do not constitute a complete conclusion; human review is required.")
    return answer
