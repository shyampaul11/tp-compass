"""One-run, memory-only credential setup and real milestone verification."""
from datetime import datetime, timezone
import json
import math
import os
import time

import httpx

from . import corpus, services, workflow
from .__main__ import QUESTIONS, display, embedding_cache, verified_matches

INDEX_NAME = "tp-compass-mvp"
REPORT = corpus.PUBLIC / "pinecone-connection.json"
CREATE_BODY = {"name": INDEX_NAME, "vector_type": "dense", "dimension": 1024,
               "metric": "cosine", "spec": {"serverless": {"cloud": "aws", "region": "us-east-1"}}}


class SetupError(ValueError):
    """A deliberately safe, fixed message: never a raw HTTP request or provider body."""


def validate_index(data):
    if (data.get("name") != INDEX_NAME or data.get("dimension") != 1024
            or data.get("metric") != "cosine" or data.get("vector_type") != "dense"
            or data.get("embed") or data.get("schema")):
        raise SetupError("Existing index is incompatible; it was preserved without changes. Need a dense 1024/cosine vector index with no hosted model or document schema.")
    spec = data.get("spec", {}).get("serverless", {})
    if not spec or spec.get("read_capacity", {}).get("mode", "OnDemand") != "OnDemand":
        raise SetupError("Index is not ordinary on-demand serverless; preserved without enabling or changing paid capacity.")
    # Reuse the same strict host validation as the actual application.
    validation_client = services.Pinecone("validation-only", data.get("host", ""), "validation")
    validation_client.client.close()
    return data


def ensure_index(key, transport=None, sleep=time.sleep):
    if not key or not key.strip():
        raise SetupError("API key is missing; use the hidden local terminal prompt.")
    with httpx.Client(base_url="https://api.pinecone.io", timeout=30, trust_env=False,
                      follow_redirects=False, transport=transport,
                      headers={"Api-Key": key, "X-Pinecone-Api-Version": "2025-10"}) as client:
        response = client.get(f"/indexes/{INDEX_NAME}")
        created = False
        if response.status_code == 404:
            response = client.post("/indexes", json=CREATE_BODY)
            if response.status_code == 409:
                response = client.get(f"/indexes/{INDEX_NAME}")
            elif response.is_success:
                created = True
        if not response.is_success:
            raise SetupError(f"Pinecone index request returned HTTP {response.status_code}. No plan upgrade, deletion or alternative paid setting was attempted.")
        data = validate_index(response.json())
        for _ in range(30):
            if data.get("status", {}).get("ready") is True:
                return data, created
            sleep(2)
            response = client.get(f"/indexes/{INDEX_NAME}")
            if not response.is_success:
                raise SetupError(f"Index readiness check returned HTTP {response.status_code}; existing resources preserved.")
            data = validate_index(response.json())
        raise SetupError("Index is still initializing; rerun safely later to reuse it. No resources were deleted.")


def fetch_vectors(pc, ids):
    params = [("namespace", pc.namespace)] + [("ids", cid) for cid in ids]
    response = pc.client.get("/vectors/fetch", params=params)
    if not response.is_success:
        raise SetupError(f"Vector fetch returned HTTP {response.status_code}; no existing data was replaced.")
    return response.json().get("vectors", {})


def verify_existing(existing, chunks, vectors):
    """Preserve any existing ID with differing data; allow only identical reuse."""
    for chunk, vector in zip(chunks, vectors):
        previous = existing.get(chunk.id)
        if previous is None:
            continue
        values = previous.get("values", [])
        same_values = len(values) == len(vector) and all(
            isinstance(a, (int, float)) and math.isclose(a, b, rel_tol=1e-5, abs_tol=1e-6)
            for a, b in zip(values, vector))
        if previous.get("metadata") != chunk.metadata() or not same_values:
            raise SetupError("Existing vector conflict in the milestone namespace; stopped without overwriting it.")


def save_report(report):
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")


def record_progress(report):
    summary = (
        "\n\n## Live Pinecone connection attempt — " + report["time_utc"] + "\n\n"
        + "Actual status: **" + report["status"] + "**. "
        + "Index target: `tp-compass-mvp`; dense 1024-dimensional cosine vector API; no hosted embedding model. "
        + "Index/configuration verified: " + str(report.get("index_verified", False)) + ". "
        + "Approved public chunks verified in Pinecone: " + str(report.get("verified_chunks", 0)) + ". "
        + "Live retrieval/quotation/draft-label verification: " + str(report.get("live_passed", False)) + ". "
        + "Non-secret evidence: `data/public/pinecone-connection.json`. "
        + report.get("error", "")
        + " No existing indexes were deleted or reconfigured; no plan/billing changes, hosted embedding, paid evaluation or fictional policy ingestion occurred. "
        + "Key was supplied through a hidden local prompt and was not written to source or report files.\n"
    )
    with (corpus.ROOT / "PROGRESS.md").open("a", encoding="utf-8") as stream:
        stream.write(summary)


def main():
    report = {"time_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
              "index_verified": False, "verified_chunks": 0, "live_passed": False}
    save_report(report)
    try:
        print("Stage 2/4: checking or creating the vector index; no plan upgrades/extras.", flush=True)
        data, created = ensure_index(os.getenv("PINECONE_API_KEY", ""))
        report.update(index_verified=True, created=created, index={k: data[k] for k in
                       ("name", "host", "dimension", "metric", "vector_type")},
                      hosted_embedding=False, deployment=data.get("spec"),
                      plan_handling="Current key/project entitlements only; AWS us-east-1 on-demand if created; no billing API calls")
        os.environ["PINECONE_INDEX_HOST"] = data["host"]
        save_report(report)
        print("Stage 3/4: verifying seven public vectors; preserving any existing data.", flush=True)
        chunks = corpus.load_chunks()
        if len(chunks) != 7:
            raise SetupError("Expected exactly seven approved public chunks; no upload attempted.")
        ollama = services.Ollama()
        namespace, vectors = embedding_cache(chunks, ollama)
        report["namespace"] = namespace
        pc = services.Pinecone(os.environ["PINECONE_API_KEY"], data["host"], namespace,
                                allowed_chunks=chunks)
        pc.check_dimension()  # Confirms this host accepts the application's vector data API.
        ids = [c.id for c in chunks]
        existing = fetch_vectors(pc, ids)
        verify_existing(existing, chunks, vectors)
        missing = [(c, v) for c, v in zip(chunks, vectors) if c.id not in existing]
        report["uploaded_this_run"] = pc.upsert([c for c, _ in missing], [v for _, v in missing]) if missing else 0
        for _ in range(20):
            actual = fetch_vectors(pc, ids)
            verify_existing(actual, chunks, vectors)
            if set(ids).issubset(actual):
                report["verified_chunks"] = len(ids)
                break
            time.sleep(2)
        if report["verified_chunks"] != 7:
            raise SetupError("Upsert accepted but seven vectors not yet visible; rerun safely after indexing catches up.")
        save_report(report)
        print("Stage 4/4: live Pinecone retrieval -> LangGraph -> local Qwen answer.", flush=True)
        question, status = QUESTIONS["draft-benefit-test"]
        matches = []
        def retrieve(q):
            found = pc.query(ollama.embed(q), status)
            matches.extend({"id": m["id"], "score": m.get("score")} for m in found)
            return verified_matches(found, chunks, status)
        start = time.perf_counter()
        result = workflow.run(question, retrieve, ollama.generate)
        report["matches"] = matches
        report["elapsed_seconds"] = round(time.perf_counter() - start, 2)
        report["answer"] = {k: result[k] for k in ("status", "claims", "citations", "reason")}
        report["live_passed"] = (result["status"] == "supported" and any(
            c["source_id"] == "oecd-ch7-draft-2026" and c["paragraph"] == "7.13"
            and 8 in c["pages"] and c["status"] == "consultation_draft"
            for c in result["citations"]))
        display(result)
        if not report["live_passed"]:
            raise SetupError("Live evidence/answer did not pass the paragraph 7.13/page 8/draft-label checks; see non-secret report.")
        report["status"] = "complete"
        print("LIVE CHECK COMPLETE: seven public chunks verified, live retrieval and exact draft citations passed.", flush=True)
    except SetupError as exc:
        report.update(status="incomplete", error=str(exc))
        print("SETUP STOPPED:", str(exc), flush=True)
    except Exception as exc:
        # Never print exception request headers, raw provider bodies or secret values.
        report.update(status="incomplete", error=f"Operation stopped safely ({type(exc).__name__}); check local services/configuration.")
        print(report["error"], flush=True)
    finally:
        save_report(report)
        record_progress(report)
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
