"""Provision and verify one replacement, preserve old data, evaluate once."""
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import time

import httpx

from . import corpus
from .chapter_vii import atomic_json, namespace
from .connect_pinecone import fetch_vectors, verify_existing
from .hybrid import Documents, Retrieval, ensure_index, INDEX, SCHEMA
from .reranker import LocalReranker, SETTINGS

DATA = corpus.ROOT / "data" / "hybrid"
CONFIG = DATA / "configuration.json"
REPORT = DATA / "run.json"


def identity(research):
    return hashlib.sha256(json.dumps(["hybrid-v1", research.digest,
        [c.id for c in research.chunks], SCHEMA, SETTINGS], sort_keys=True).encode()).hexdigest()


def load_retrieval(research):
    try:
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        if config.get("ready") is not True or config.get("identity") != identity(research) or config.get("index") != INDEX:
            raise ValueError("Hybrid configuration is stale or not verified; run the milestone setup")
        if config.get("namespace") != namespace(research.chunks, research.digest, "hybrid-v1"):
            raise ValueError("Hybrid configuration namespace mismatch; no query sent")
    except (OSError, json.JSONDecodeError):
        raise ValueError("Hybrid retrieval is not configured; run scripts/Run-TPCompass.ps1 -VerifyMilestone") from None
    docs = Documents(research.key, config["host"], config["namespace"], research.chunks)
    return Retrieval(research, docs, LocalReranker())


def preserve_old(research, vectors):
    from .milestone2 import check_m1
    m1 = check_m1(research)
    pc = research.pc(research.chunks, "paragraph")
    try:
        records = {}
        for start in range(0, len(research.chunks), 40):
            records.update(fetch_vectors(pc, [c.id for c in research.chunks[start:start+40]]))
        verify_existing(records, research.chunks, vectors)
        if len(records) != len(research.chunks):
            raise ValueError("Previous M2 records not all visible; no replacement mutation performed")
        return {"m1": m1, "m2_namespace": pc.namespace, "m2_verified_unchanged": len(records)}
    finally:
        pc.client.close()


def ingest(docs, chunks, vectors):
    records = {}
    for start in range(0, len(chunks), 25):
        records.update(docs.fetch([c.id for c in chunks[start:start+25]]))
    docs.verify(records, chunks, vectors)
    uploaded = 0
    for start in range(0, len(chunks), 20):
        missing = [(c, v) for c, v in zip(chunks[start:start+20], vectors[start:start+20]) if c.id not in records]
        if missing:
            uploaded += docs.upsert([c for c, _ in missing], [v for _, v in missing])
    for _ in range(20):
        actual = {}
        for start in range(0, len(chunks), 25):
            actual.update(docs.fetch([c.id for c in chunks[start:start+25]]))
        docs.verify(actual, chunks, vectors)
        if all(c.id in actual for c in chunks):
            return {"namespace": docs.namespace, "verified": len(chunks), "uploaded_this_run": uploaded}
        time.sleep(2)
    raise ValueError("Document writes accepted but not fully visible yet; rerun safely")


def run_milestone(research, evaluate_questions=True):
    from .milestone2 import cached_vectors, candidates, evaluate
    report = {"status": "running", "time_utc": datetime.now(timezone.utc).isoformat(),
              "identity": identity(research), "reranker": SETTINGS, "models": research.models,
              "runtimes": {name: version(name) for name in ("onnxruntime", "tokenizers", "numpy", "langgraph", "httpx")},
              "human_verification": "awaiting_human_verification"}
    DATA.mkdir(parents=True, exist_ok=True)
    atomic_json(REPORT, report)
    try:
        research.verify_index()
        vectors = cached_vectors(research.chunks, research.digest, research.ollama.embed)
        report["old_before"] = preserve_old(research, vectors)
        reranker = LocalReranker()
        index, created = ensure_index(research.key)
        report.update(index={k: index.get(k) for k in ("name", "host", "schema", "deployment", "read_capacity")},
                      created=created, entitlement="Existing key/project accepted the on-demand document schema; no plan/billing changes")
        atomic_json(REPORT, report)
        ns = namespace(research.chunks, research.digest, "hybrid-v1")
        docs = Documents(research.key, index["host"], ns, research.chunks)
        report["ingestion"] = ingest(docs, research.chunks, vectors)
        atomic_json(REPORT, report)
        research._hybrid = Retrieval(research, docs, reranker)
        vector = research.ollama.embed("intra-group services benefit test")
        dense = docs.search({"type": "dense_vector", "fields": ["embedding"], "values": vector}, "published")
        keyword = docs.search({"type": "text", "fields": ["body"], "query": "intra-group services benefit test"}, "published")
        if not dense or not keyword:
            raise ValueError("Replacement not yet searchable through both branches; old index preserved")
        report["branches_verified"] = {"dense_matches": len(dense), "managed_bm25_matches": len(keyword)}
        report["old_after_ingest"] = preserve_old(research, vectors)
        atomic_json(CONFIG, {"ready": True, "index": INDEX, "host": index["host"], "namespace": ns,
                            "identity": identity(research), "reranker": SETTINGS})
        atomic_json(REPORT, report)
        if not evaluate_questions:
            report["old_after"] = preserve_old(research, vectors)
            report["status"] = "prepared_without_evaluation"
            return
        case_path = corpus.ROOT / "evaluations" / "rag-candidates.json"
        cases = json.loads(case_path.read_text(encoding="utf-8"))
        if cases != candidates(research.chunks):
            raise ValueError("Candidate expectations changed; preserve and reconcile before evaluation")
        evaluation = evaluate(research, cases, DATA / "evaluation-results.json")
        report["evaluation_cases"] = len(evaluation["cases"])
        report["evaluation_errors"] = sum("error" in c for c in evaluation["cases"])
        report["old_after"] = preserve_old(research, vectors)
        report["status"] = "complete" if not report["evaluation_errors"] else "complete_with_evaluation_errors"
        docs.client.close()
    except (ValueError, httpx.HTTPError, KeyError, OSError):
        report["status"] = "blocked"
        report["error"] = "Hybrid setup/evaluation stopped: inspect local terminal's sanitized error; old index/data preserved; no paid fallback"
        raise
    finally:
        atomic_json(REPORT, report)


if __name__ == "__main__":
    from .milestone2 import Research
    try:
        run_milestone(Research())
    except (ValueError, httpx.HTTPError, KeyError, OSError) as exc:
        print("Stopped:", str(exc) if isinstance(exc, ValueError) else "Connection or local artifact check failed; no secret displayed")
        raise SystemExit(1) from None
