"""Explicit fictional exercise of the approved minimal workspace; local model only.

Public evidence must already exist in the verified fictional assessment cache.
No credential, embedding, Pinecone call, index write or automatic final approval.
Only sanitized counts are written inside the project.
"""
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from .assessment import Application, LocalBackend
from .chapter_vii import EDITIONS, ROOT, atomic_json, load_chunks
from .private_store import Store
from .services import Ollama


def run():
    store = Store()
    protocol = store.root / "verification" / "minimal-workspace-exercise.json"
    report_path = ROOT / "data/application/minimal-workspace-verification.json"
    original = next(r for r in store.list() if r.get("verification_simulated_inputs")
                    and len(r.get("research_cache", {})) == 20
                    and "WORKSPACE-REVIEW" not in r["policy"]["filename"])
    assert original["policy"]["filename"].startswith("FICTIONAL")
    original_hash = hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest()
    chunks = {c.id: json.loads(json.dumps(asdict(c))) for c in load_chunks()}
    sealed = {cid: {k: v for k, v in c.items() if k not in ("word_pages", "word_units")}
              for cid, c in chunks.items()}
    snapshot = original["source_snapshot"]
    expected_sources = [{"id": s.id, "version": s.version, "sha256": s.sha256} for s in EDITIONS]
    if snapshot["sources"] != expected_sources:
        raise ValueError("Cached fictional source snapshot differs from the sealed approved corpus")
    for values in original["research_cache"].values():
        if any(c != sealed.get(c.get("id")) for c in values):
            raise ValueError("Cached public evidence differs from sealed source metadata/text")
    ollama = Ollama()
    models = ollama.models()
    if (models["qwen3:4b-instruct"] != snapshot["generation_digest"]
            or models["qwen3-embedding:0.6b"] != snapshot["embedding_digest"]):
        raise ValueError("Installed local model revisions differ from the saved snapshot")

    class CachedLocalBackend(LocalBackend):
        def __init__(self):
            self.research = SimpleNamespace(ollama=ollama)

        def snapshot(self):
            return deepcopy(snapshot)

        def search(self, area, scope):
            raise ValueError("A cached public query is missing; this exercise permits no cloud call")

        def resolve(self, cid):
            return deepcopy(sealed.get(cid))

    app = Application(store, CachedLocalBackend, background=False)
    if protocol.exists():
        manifest = json.loads(protocol.read_text())
        record = store.get(manifest["assessment_id"])
    else:
        record = app.create_policy("FICTIONAL-WORKSPACE-REVIEW.pdf", Path(original["policy"]["path"]).read_bytes())
        def setup(r):
            r.update(verification_simulated_inputs=True, research_cache=deepcopy(original["research_cache"]),
                     verification_scope="Minimal workspace: local Qwen with sealed cached public evidence only")
        record = store.mutate(record["id"], setup)
        atomic_json(protocol, {"assessment_id": record["id"], "original_id": original["id"]})
    report = {"time_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
              "private_security_verified": store.security["verified"], "cloud_calls": 0,
              "fixture": "Four-page fictional policy; simulated fact/clarification actions, no final approval",
              "human_verification": "awaiting_human_verification", "models": {
                  k: models[k] for k in ("qwen3:4b-instruct", "qwen3-embedding:0.6b")}}
    atomic_json(report_path, report)
    print("Local fictional assessment: sealed cache, ten areas, no cloud calls. Progress is saved privately.", flush=True)
    if record["state"] == "awaiting_fact_confirmation":
        record = app.confirm_facts(record["id"], record["revision"], record["facts"], confirmed=True)
    if record["state"] == "awaiting_clarification":
        app.answer_clarifications(record["id"], record["revision"], {q["id"]: "Unknown" for q in record["clarifications"]})
    record = store.get(record["id"])
    findings = record["findings"]
    report.update(status="awaiting_human_review" if record["state"] == "awaiting_review" else "incomplete",
                  state=record["state"], areas=len(findings), approval=record["approval"],
                  elapsed_seconds=round((datetime.fromisoformat(record["updated_at"]) - datetime.fromisoformat(record["created_at"])).total_seconds(), 2),
                  strengths=sum(bool(f.get("strength")) for f in findings), actions=sum(bool(f.get("action")) for f in findings),
                  search_tool_attempts=record["budgets"]["searches"],
                  operation_failures=[{"operation": e.get("operation"), "type": e.get("type")}
                                      for e in record["events"] if e["kind"] == "operation_failed"],
                  areas_summary=[{"area": f["area"], "status": f["status"], "strength": bool(f.get("strength")),
                                  "action": bool(f.get("action")), "content_version": f.get("content_version"),
                                  "gaps": len(f["gaps"]), "published_citations": len(f["published"]),
                                  "draft_citations": len(f["proposed"])} for f in findings])
    count = 0
    for f in findings:
        for c in f["published"] + f["proposed"] + f.get("strength_support", {}).get("published", []):
            assert all(c[k] == v for k, v in sealed[c["id"]].items())
            count += 1
    report["exact_source_metadata_checks"] = count
    report["original_assessment_unchanged"] = original_hash == hashlib.sha256(
        json.dumps(store.get(original["id"]), sort_keys=True).encode()).hexdigest()
    atomic_json(report_path, report)
    print(json.dumps({k: report[k] for k in ("status", "areas", "strengths", "actions", "operation_failures")}), flush=True)
    return 0 if report["status"] == "awaiting_human_review" else 1


if __name__ == "__main__":
    raise SystemExit(run())
