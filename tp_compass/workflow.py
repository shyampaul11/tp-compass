"""Actual LangGraph with deterministic evidence and output-validation boundaries."""
from dataclasses import asdict
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from .corpus import clean
from .services import ModelAnswer


class State(TypedDict, total=False):
    question: str
    evidence: list
    status: str
    claims: list
    citations: list
    reason: str
    generation_attempts: int


def run(question, retrieve, generate, required_units=()):
    def retrieval(state):
        evidence = retrieve(state["question"])
        return {"evidence": evidence}

    def generation(state):
        evidence = state["evidence"]
        if not evidence:
            return {"status": "insufficient", "claims": [], "citations": [],
                    "reason": "No verified evidence was retrieved from this small source subset."}
        error = ""
        partial = None
        best_coverage = -1
        required = set(required_units)
        available = {(c.source_id, c.paragraph) for c in evidence}
        for attempt in range(1, 3):
            try:
                answer = ModelAnswer.model_validate(generate(state["question"], evidence, error))
                if answer.status == "insufficient":
                    if answer.claims:
                        raise ValueError("Insufficient answers must not contain claims")
                    return {"status": "insufficient", "claims": [], "citations": [],
                            "reason": "Retrieved evidence is insufficient to answer this question.",
                            "generation_attempts": attempt}
                if not answer.claims:
                    raise ValueError("A supported answer needs an evidence quotation")
                citations = []
                claims = []
                for claim in answer.claims:
                    aliases = {f"E{i}": c for i, c in enumerate(evidence, 1)}
                    if claim.citation not in aliases:
                        raise ValueError("Citation must name a supplied evidence ID")
                    chunk = aliases[claim.citation]
                    if clean(claim.quote) not in clean(chunk.text):
                        raise ValueError("Quote must be copied exactly from the cited passage")
                    citation = asdict(chunk)
                    citation["pages"] = list(chunk.pages)
                    citation["label"] = claim.citation
                    citations.append(citation)
                    claims.append(claim.model_dump())
                result = {"status": "supported", "claims": claims, "citations": citations,
                          "reason": "Exact quotation provenance validated; relevance and interpretation need human review.",
                          "generation_attempts": attempt}
                cited = {(c["source_id"], c["paragraph"]) for c in citations}
                missing = required - cited
                if not missing:
                    return result
                # Reuse the same two-attempt allowance as schema/quote repair.
                # Never add quotations deterministically to manufacture coverage.
                covered = len(required & cited)
                if covered > best_coverage:
                    partial, best_coverage = result, covered
                if not required.issubset(available) or len(required) > 4:
                    return result
                error = ("Primary quotation coverage is incomplete. Select relevant supplied sentence IDs "
                         "from each required source/paragraph, at most four IDs. Missing: " +
                         "; ".join(f"{source} paragraph {unit}" for source, unit in sorted(missing)))
            except ValueError as exc:
                # Do not put model response contents or private inputs into diagnostics.
                error = "Invalid schema, incomplete output or unverifiable citation/quote; return valid short JSON."
                last_type = type(exc).__name__
        if partial is not None:
            return partial | {"generation_attempts": 2}
        return {"status": "insufficient", "claims": [], "citations": [],
                "reason": f"Output validation failed after one repair ({last_type}); human review required.",
                "generation_attempts": 2}

    def validation(state):
        if state.get("status") not in ("supported", "insufficient"):
            return {"status": "insufficient", "claims": [], "citations": [],
                    "reason": "Workflow did not produce a valid result."}
        return {}

    # Runtime graph tests cover this TypedDict; ty cannot match LangGraph's bound.
    graph = StateGraph(State)  # ty: ignore[invalid-argument-type]
    graph.add_node("retrieve", retrieval)
    graph.add_node("generate_or_abstain", generation)
    graph.add_node("validate", validation)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "generate_or_abstain")
    graph.add_edge("generate_or_abstain", "validate")
    graph.add_edge("validate", END)
    with tracing_context(enabled=False):
        return graph.compile().invoke({"question": question}, {"recursion_limit": 8})
