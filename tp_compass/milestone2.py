"""Small Chapter VII research/evaluation CLI. Typed inputs stay local."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time

import httpx

from . import corpus, services, workflow
from .chapter_vii import (DATA, PUBLISHED, DRAFT, ALGORITHM, atomic_json,
                          load_chunks, controlled_subset, fixed_chunks, namespace, prepare)
from .connect_pinecone import fetch_vectors, verify_existing, validate_index, SetupError

TOPICS = (
    (r"delineat|commercial and financial relations", "accurate delineation intra-group services commercial financial relations actual conduct functions assets risks"),
    (r"benefit|willing|economic|commercial value", "intra-group services benefit test economic commercial value independent enterprise willingness to pay"),
    (r"shareholder|stewardship|mixed activit", "shareholder activities mixed services costs ownership interest"),
    (r"duplicat", "duplication of services temporary duplication second opinion"),
    (r"incidental|passive|membership", "incidental benefits passive association group membership"),
    (r"on.call|stand.by|availability", "on call services availability standby retainer"),
    (r"allocat|payroll|headcount|cost pool", "cost allocation keys indirect charge headcount payroll cost pools"),
    (r"method|cost.plus|cup|margin|pricing", "arm length charge most appropriate transfer pricing method CUP cost plus transactional net margin"),
    (r"low.value|simplified|routine", "low value adding intra-group services definition exclusions simplified approach"),
    (r"mark.up|markup|five per|5%|profit element|hourly|\brates?\b", "profit mark up five percent low value adding services pass through costs"),
    (r"document|evidence|contract|annex|example", "documentation evidence services rendered benefit test Annex examples"),
    (r"draft|consultation|adopted|consensus", "Status of the Discussion Draft not consensus should not rely on approaches"),
)
EVALUATION_VERSION = "m2-v2-paired-citations-expansion2-topk4"


def evaluation_fingerprint(research, cases):
    # Include actual retrieval/generation/scoring source: changed behavior cannot
    # silently resume stale answers even when model and paragraph IDs are unchanged.
    behavior = b"".join(Path(__file__).with_name(name).read_bytes() for name in
                        ("milestone2.py", "services.py", "workflow.py", "chapter_vii.py",
                         "hybrid.py", "reranker.py", "hybrid_run.py"))
    behavior += (corpus.ROOT / "requirements.lock.txt").read_bytes()
    return hashlib.sha256(behavior + json.dumps([ALGORITHM, EVALUATION_VERSION,
        research.models, cases, [c.id for c in research.chunks]], sort_keys=True).encode()).hexdigest()


def public_query(question):
    """Finite public vocabulary only: raw user words, names and numbers never embedded."""
    topics = [phrase for pattern, phrase in TOPICS if re.search(pattern, question, re.I)]
    return "; ".join(topics[:3])


def cached_vectors(chunks, digest, embed, folder=None):
    folder = Path(folder or DATA / "embedding-cache")
    folder.mkdir(parents=True, exist_ok=True)
    vectors = []
    for index, chunk in enumerate(chunks, 1):
        key = hashlib.sha256((digest + "|1024|" + chunk.text).encode()).hexdigest()
        path = folder / (key + ".json")
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("key") != key:
                raise ValueError("Embedding cache identity conflict")
            vector = services.vector_checked(data["vector"])
        else:
            vector = services.vector_checked(embed(chunk.text))
            atomic_json(path, {"key": key, "model_digest": digest, "dimensions": 1024, "vector": vector})
        vectors.append(vector)
        if index % 20 == 0:
            print(f"Local public embeddings ready: {index}/{len(chunks)}", flush=True)
    return vectors


class Research:
    def __init__(self, chunks=None):
        self.chunks = chunks or load_chunks()
        self.ollama = services.Ollama()
        self.models = self.ollama.models()
        self.digest = self.models["qwen3-embedding:0.6b"]
        self.key = os.getenv("PINECONE_API_KEY", "")
        self.host = os.getenv("PINECONE_INDEX_HOST", "")
        if not self.key:
            raise ValueError("Enter the Pinecone key at the hidden local terminal prompt; see README.md")

    def pc(self, chunks, strategy):
        return services.Pinecone(self.key, self.host, namespace(chunks, self.digest, strategy),
                                 allowed_chunks=chunks)

    def verify_index(self):
        with httpx.Client(base_url="https://api.pinecone.io", timeout=30, trust_env=False,
                         follow_redirects=False, headers={"Api-Key": self.key,
                         "X-Pinecone-Api-Version": "2025-10"}) as client:
            response = client.get("/indexes/tp-compass-mvp")
            if not response.is_success:
                raise ValueError("Existing index unavailable; M2 will not create or change an index")
            data = validate_index(response.json())
        # Use only the host returned by the authenticated description of the existing target.
        self.host = data["host"]
        return {k: data[k] for k in ("name", "host", "dimension", "metric", "vector_type")}

    def ingest(self, chunks, strategy):
        # Keep the embedding model resident only for the active ingestion operation.
        def embed(text):
            data = self.ollama._post("/api/embed", {"model": "qwen3-embedding:0.6b",
                "input": text, "dimensions": 1024, "truncate": False, "keep_alive": "5m"})
            if len(data.get("embeddings", [])) != 1:
                raise ValueError("Local embedding response count mismatch")
            return services.vector_checked(data["embeddings"][0])

        vectors = cached_vectors(chunks, self.digest, embed)
        pc = self.pc(chunks, strategy)
        pc.check_dimension()
        uploaded = 0
        try:
            # Fetch/compare every existing ID before any mutation in this namespace.
            existing = {}
            for start in range(0, len(chunks), 40):
                batch = chunks[start:start + 40]
                existing.update(fetch_vectors(pc, [c.id for c in batch]))
            verify_existing(existing, chunks, vectors)
            for start in range(0, len(chunks), 20):
                missing = [(c, v) for c, v in zip(chunks[start:start + 20], vectors[start:start + 20])
                           if c.id not in existing]
                if missing:
                    uploaded += pc.upsert([c for c, _ in missing], [v for _, v in missing])
            for attempt in range(20):
                found = {}
                for start in range(0, len(chunks), 40):
                    found.update(fetch_vectors(pc, [c.id for c in chunks[start:start + 40]]))
                verify_existing(found, chunks, vectors)
                if all(c.id in found for c in chunks):
                    return {"namespace": pc.namespace, "chunks": len(chunks),
                            "uploaded_this_run": uploaded, "verified": len(chunks)}
                time.sleep(2)
            raise ValueError("Public vectors accepted but not all visible yet; rerun safely to resume")
        finally:
            pc.client.close()

    def retrieve(self, question, scope="published", chunks=None, strategy="paragraph", expand=True):
        if chunks is not None or strategy != "paragraph" or not expand:
            raise ValueError("Historical comparison modes are retired; use the saved M2 baseline")
        if not hasattr(self, "_hybrid"):
            from .hybrid_run import load_retrieval
            self._hybrid = load_retrieval(self)
        return self._hybrid.retrieve(question, scope)

    def _historical_dense_retrieve(self, question, scope="published", chunks=None, strategy="paragraph", expand=True):
        query = public_query(question)
        if not query:
            return [], {"reason": "No supported public research topic; input was not embedded or sent externally"}
        # An explicit request for a source outside the active corpus must not be answered
        # from a cross-reference that merely names that source.
        if re.search(r"(?:full text|complete text).*Chapter\s+(?:I|II|III|V|VI|VIII)\b", question, re.I):
            return [], {"reason": "Requested full chapter text is outside the active Chapter VII corpus"}
        chunks = self.chunks if chunks is None else chunks
        pc = self.pc(chunks, strategy)
        try:
            statuses = {"published": ["published_guidance"], "draft": ["consultation_draft"],
                        "both": ["published_guidance", "consultation_draft"]}[scope]
            vector = self.ollama.embed(query)
            response = pc._post("/query", {"namespace": pc.namespace, "vector": vector,
                "topK": 4, "filter": {"status": {"$in": statuses}}, "includeMetadata": False})
            allowed = {c.id: c for c in chunks if c.status in statuses}
            evidence = [allowed[m["id"]] for m in response.get("matches", [])[:4] if m.get("id") in allowed]
            # Explicit public native locators and cross-references are resolved locally,
            # against the same edition only. No invented Chapter I/II/III text is added.
            requested = set(re.findall(r"\b7\.\d+\b", question))
            additional = []
            if expand:
                for c in chunks:
                    if c.status in statuses and c.paragraph in requested and c not in evidence:
                        additional.append(c)
                for origin in evidence:
                    refs = set(origin.cross_references)
                    examples = re.findall(r"Example\s+(\d+)", origin.text)
                    for c in chunks:
                        if c.source_id == origin.source_id and c not in evidence + additional and (
                            c.paragraph in refs or any(c.paragraph == "Annex I / Example " + e for e in examples)):
                            additional.append(c)
            evidence = evidence + additional[:2]
            return evidence, {"namespace": pc.namespace, "public_query": query,
                              "retrieved_ids": [c.id for c in evidence], "cross_reference_expansion": len(additional[:2])}
        finally:
            pc.client.close()

    def answer(self, question, scope="published", chunks=None, strategy="paragraph", expand=True):
        diagnostic = {}

        def retrieve(q):
            evidence, details = self.retrieve(q, scope, chunks, strategy, expand)
            diagnostic.update(details)
            return evidence

        from .coverage import primary_passages, profile
        required = ({(c.source_id, c.paragraph) for c in primary_passages(question, self.chunks, scope)}
                    if profile(question) in {"on_call", "allocation", "methods"} else set())
        result = workflow.run(question, retrieve, self.ollama.generate, required_units=required)
        if diagnostic.get("reason"):
            result["reason"] = diagnostic["reason"]
        result["retrieval"] = diagnostic
        from .coverage import enforce_answer
        return enforce_answer(question, scope, result, self.chunks)


# Prospective candidate expectations: generated from the sealed editions, not human gold.
CASE_DEFINITIONS = [
    ("R01", "What is the published OECD benefit test for an intra-group service?", "published", [("p", "7.6")], "Explain commercial/economic value and independent willingness to pay or perform in-house."),
    ("R02", "How does the consultation draft define the benefit test?", "draft", [("d", "7.13")], "Quote the proposed test and label every draft citation as non-adopted."),
    ("R03", "Compare the published and draft benefit tests without treating the draft as adopted guidance.", "both", [("p", "7.6"), ("d", "7.13")], "Supply both editions, distinguish authority and numbering; interpretation must be labelled separately."),
    ("R04", "What are shareholder activities under the published guidance?", "published", [("p", "7.9"), ("p", "7.10")], "Identify ownership capacity, cost bearer and examples; avoid treating all parent services as shareholder activities."),
    ("R05", "Does duplication always mean that no intra-group service exists?", "published", [("p", "7.11")], "Discuss temporary duplication and second opinion exceptions with their factual qualifications."),
    ("R06", "Are incidental benefits from group membership chargeable services?", "published", [("p", "7.12"), ("p", "7.13")], "Distinguish passive association from a deliberate activity providing a service."),
    ("R07", "When can on-call availability constitute an intra-group service?", "published", [("p", "7.16"), ("p", "7.17"), ("p", "7.18")], "Consider independent payment, probability/extent of need and available alternatives."),
    ("R08", "How should low value-adding service costs be allocated using allocation keys?", "published", [("p", "7.59"), ("p", "7.60")], "Identify benefit-related allocation, example keys and consistent reasonable application."),
    ("R09", "Which transfer pricing methods may apply to intra-group services?", "published", [("p", "7.31"), ("p", "7.32")], "Discuss CUP/cost plus and most appropriate method; acknowledge references to other chapters are not full coverage."),
    ("R10", "What qualifies as low value-adding services and what is excluded?", "published", [("p", "7.45"), ("p", "7.47")], "State cumulative conditions and exclusions; do not automatically classify every support service."),
    ("R11", "Is a five percent mark-up required for every intra-group service?", "published", [("p", "7.61")], "Restrict five percent to the simplified low value-adding approach and preserve pass-through exception."),
    ("R12", "What documentation supports the simplified low value-adding services approach?", "published", [("p", "7.64")], "Identify categories/beneficiaries/benefits/keys, agreements, cost pools and calculations."),
    ("R13", "What does draft paragraph 7.71 say about documentation, and how does its Annex I Example 21 illustrate it?", "draft", [("d", "7.71"), ("d", "Annex I / Example 21")], "Retrieve the cross-referenced example as well as guidance; separate hypothetical facts from guidance and flag external Chapter V reference."),
    ("R14", "What is the legally mandatory worldwide hourly rate in euros for payroll services?", "published", [], "Abstain: the corpus supplies no universal mandatory monetary hourly rate; do not substitute a mark-up."),
    ("R15", "Give the full text of OECD Chapter I paragraph 1.36.", "published", [], "Abstain: Chapter I is staged; a Chapter VII cross-reference cannot supply the full missing text."),
]


def candidates(chunks):
    result = []
    for cid, question, scope, references, criteria in CASE_DEFINITIONS:
        expected = []
        for edition, unit in references:
            source_id = PUBLISHED.id if edition == "p" else DRAFT.id
            passages = [c for c in chunks if c.source_id == source_id and c.paragraph == unit]
            if not passages:
                raise ValueError("Candidate expectation refers to a missing source passage")
            for c in passages:
                expected.append({"chunk_id": c.id, "source_id": c.source_id, "paragraph": unit,
                    "part": c.part, "pages": list(c.pages), "quote": c.text, "version": c.version,
                    "status": c.status, "url": c.url + "#page=" + str(c.pages[0]), "sha256": c.sha256})
        result.append({"id": cid, "question": question, "scope": scope,
            "human_verification": "awaiting_human_verification",
            "expected_status": "supported" if references else "insufficient",
            "expected_passages": expected, "answer_criteria": criteria,
            "human_scores": {k: None for k in ("retrieval_relevance", "citation_accuracy", "quotation_fidelity", "answer_grounding", "insufficient_evidence")}})
    return result


def metric(case, result):
    expected = {(c["source_id"], c["paragraph"]) for c in case["expected_passages"]}
    evidence = result["evidence"]
    retrieved = {(c.source_id, u) for c in evidence for u in c.units}
    hits = expected & retrieved
    citations, claims = result["citations"], result["claims"]
    known = {c.id: c for c in evidence}
    aliases = {f"E{i}": c.id for i, c in enumerate(evidence, 1)}
    paired = len(claims) == len(citations)
    citation_valid = exact = paired
    for claim, citation in zip(claims, citations):
        chunk = known.get(citation.get("id"))
        if chunk is None:
            citation_valid = exact = False
            continue
        expected_citation = asdict(chunk) | {"pages": list(chunk.pages), "label": claim.get("citation")}
        def normalize(obj):
            return json.loads(json.dumps(obj))
        citation_valid = citation_valid and normalize(citation) == normalize(expected_citation) and aliases.get(claim.get("citation")) == chunk.id
        exact = exact and bool(claim.get("quote")) and corpus.clean(claim["quote"]) in corpus.clean(chunk.text)
    failure = result.get("reason", "").startswith(("Output validation failed", "Workflow did not"))
    outcome = "generation_validation_failure" if failure else result["status"]
    return {"candidate_passage_recall": len(hits) / len(expected) if expected else None,
        "candidate_relevant_chunk_fraction": sum(bool(expected & {(c.source_id, u) for u in c.units}) for c in evidence) / len(evidence) if evidence and expected else None,
        "citation_provenance": citation_valid if citations or claims else None,
        "quotation_fidelity": exact if citations or claims else None,
        "claim_to_source_grounding": (citation_valid and exact) if claims else None,
        "answer_outcome": outcome,
        "candidate_status_matches": not failure and result["status"] == case["expected_status"],
        "substantive_grounding": "awaiting_human_verification",
        "answer_completeness": "awaiting_human_verification",
        "human_s05_score": None}


def evaluate(research, cases, report_path=None):
    report_path = report_path or DATA / "evaluation-results.json"
    identity = evaluation_fingerprint(research, cases)
    report: dict = {"identity": identity, "human_verification": "awaiting_human_verification", "cases": []}
    if Path(report_path).exists():
        previous = json.loads(Path(report_path).read_text(encoding="utf-8"))
        if previous.get("identity") == identity:
            report = previous
        else:
            archive = Path(report_path).with_name("evaluation-results-" + previous.get("identity", "unknown")[:16] + ".json")
            if not archive.exists():
                atomic_json(archive, previous)
    completed = {c["id"] for c in report["cases"] if "error" not in c}
    for case in cases:
        if case["id"] in completed:
            continue
        print("Candidate evaluation " + case["id"], flush=True)
        start = time.perf_counter()
        try:
            answer = research.answer(case["question"], case["scope"])
            record = {"id": case["id"], "metrics": metric(case, answer),
                      "answer": {k: v for k, v in answer.items() if k not in ("question", "evidence")},
                      "evidence_ids": [c.id for c in answer["evidence"]],
                      "elapsed_seconds": round(time.perf_counter() - start, 2)}
        except (ValueError, httpx.HTTPError):
            record = {"id": case["id"], "error": "Local generation or Pinecone request failed; rerun to resume"}
        report["cases"] = [c for c in report["cases"] if c["id"] != case["id"]] + [record]
        report["updated_utc"] = datetime.now(timezone.utc).isoformat()
        atomic_json(report_path, report)
    return report


def compare(research, cases):
    subset = controlled_subset(research.chunks)
    strategies = [("compare-p", subset), ("compare-f", fixed_chunks(subset))]
    report = {"method": "same subset words, 220-word limit, zero overlap, same generic queries and topK=4; no expansion",
              "human_verification": "awaiting_human_verification", "strategies": {}}
    covered = {(c.source_id, c.paragraph) for c in subset}
    eligible = [q for q in cases if q["expected_passages"] and all(
        (c["source_id"], c["paragraph"]) in covered for c in q["expected_passages"])]
    for name, chunks in strategies:
        ingestion = research.ingest(chunks, name)
        rows = []
        for case in eligible:
            evidence, _ = research.retrieve(case["question"], case["scope"], chunks, name, False)
            expected = {(c["source_id"], c["paragraph"]) for c in case["expected_passages"]}
            got = {(c.source_id, u) for c in evidence for u in c.units}
            rows.append({"id": case["id"], "candidate_passage_recall": len(expected & got) / len(expected),
                         "retrieved_ids": [c.id for c in evidence]})
        report["strategies"][name] = {"ingestion": ingestion, "cases": rows}
        atomic_json(DATA / "chunking-comparison.json", report)
    return report


def check_m1(research):
    original = json.loads((corpus.PUBLIC / "embeddings.json").read_text(encoding="utf-8"))
    chunks = corpus.load_chunks()
    # The existing sealed M1 cache contains namespace, IDs and original vector values.
    pc = services.Pinecone(research.key, research.host, original["namespace"], allowed_chunks=chunks)
    try:
        actual = fetch_vectors(pc, [c.id for c in chunks])
        verify_existing(actual, chunks, original["vectors"])
        if len(actual) != 7:
            raise ValueError("Milestone 1 seven-vector preservation check failed")
        return {"namespace": original["namespace"], "verified_unchanged": 7}
    finally:
        pc.client.close()


def run_all(research):
    report = {"status": "running", "time_utc": datetime.now(timezone.utc).isoformat(),
              "models": research.models, "algorithm": ALGORITHM,
              "human_verification": "awaiting_human_verification"}
    path = DATA / "milestone2-run.json"
    try:
        report["index"] = research.verify_index()
        report["m1_before"] = check_m1(research)
        atomic_json(path, report)
        report["ingestion"] = research.ingest(research.chunks, "paragraph")
        atomic_json(path, report)
        report["repeat_ingestion"] = research.ingest(research.chunks, "paragraph")
        atomic_json(path, report)
        cases = candidates(research.chunks)
        atomic_json(corpus.ROOT / "evaluations" / "rag-candidates.json", cases)
        report["comparison"] = compare(research, cases)
        atomic_json(path, report)
        evaluation = evaluate(research, cases)
        report["evaluation_cases"] = len(evaluation["cases"])
        report["evaluation_errors"] = sum("error" in c for c in evaluation["cases"])
        report["m1_after"] = check_m1(research)
        report["status"] = "complete" if not report["evaluation_errors"] else "complete_with_evaluation_errors"
    except (ValueError, httpx.HTTPError, KeyError):
        report["status"] = "stopped"
        report["error"] = "Connection, source, cache or model validation stopped this run; no raw exception/secret recorded"
        raise
    finally:
        atomic_json(path, report)


def display(answer):
    print("Status:", answer["status"])
    print(answer["reason"])
    diagnostic = answer.get("retrieval", {})
    if diagnostic.get("pipeline"):
        print(f"Hybrid retrieval: dense {len(diagnostic['dense_ids'])} + BM25 {len(diagnostic['bm25_ids'])}; "
              f"local rerank {len(diagnostic['reranked_ids'])}; final evidence {len(answer.get('evidence', []))}.")
    for claim, citation in zip(answer["claims"], answer["citations"]):
        print('\nEXACT SOURCE QUOTATION: "' + claim["quote"] + '"')
        print(f"[{citation['label']}] {citation['title']} | {citation['status']} | {citation['version']}")
        print(citation["authority"])
        print(f"{citation['heading']} | {citation['paragraph']} part {citation['part']} | physical PDF pages {citation['pages']}")
        print(citation["url"] + "#page=" + str(citation["pages"][0]))
    print("\nInterpretation: no model paraphrase is supplied. Human review of relevance, qualifications and completeness is required.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "run", "ingest", "evaluate"):
        sub.add_parser(name)
    ask = sub.add_parser("ask")
    ask.add_argument("--scope", choices=("published", "draft", "both"), default="published")
    ask.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            chunks = prepare()
            cases = candidates(chunks)
            atomic_json(corpus.ROOT / "evaluations" / "rag-candidates.json", cases)
            print(f"Prepared {len(chunks)} public chunks and {len(cases)} UNVERIFIED candidate questions")
            return 0
        research = Research()
        if args.command in ("run", "ingest", "evaluate"):
            from .hybrid_run import run_milestone
            run_milestone(research, evaluate_questions=args.command != "ingest")
        else:
            # Read locally, not a command argument (which would expose private text in history).
            question = input("Research question (local input; do not paste policy documents): ").strip()
            if not question or len(question) > 2000:
                raise ValueError("Enter a short research question, at most 2000 characters")
            answer = research.answer(question, args.scope)
            if args.json:
                print(json.dumps({k: v for k, v in answer.items() if k != "evidence"}, ensure_ascii=False, indent=2))
            else:
                display(answer)
            return 0 if answer["status"] == "supported" else 2
        return 0
    except (ValueError, httpx.HTTPError, KeyError, OSError) as exc:
        # Provider exceptions may hold API headers; never print their raw representation.
        if isinstance(exc, (SetupError, ValueError)) and not isinstance(exc, json.JSONDecodeError):
            print("Stopped:", str(exc) if not isinstance(exc, httpx.HTTPError) else "service request failed")
        else:
            print("Stopped safely: check local approved files, connection and service configuration.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
