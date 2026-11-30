"""Explicit fictional-policy application exercise; never a broad RAG rerun."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time

from .assessment import Application, LocalBackend
from .chapter_vii import ROOT, atomic_json
from .private_store import Store

PUBLIC_REPORT = ROOT / "data" / "application" / "verification.json"


def run():
    root_store = Store()
    # A clearly labelled fictional review draft is visible in the real workspace.
    # It is never approved for the user. Protocol metadata lives separately.
    store = root_store
    app = Application(store, background=False)
    report = {"time_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
              "human_verification": "awaiting_human_verification",
              "checkpoint_actions": "Automated fictional test actions, not a real user's final approval",
              "security": {"verified": store.security["verified"], "outside_sync": True}, "targeted": []}
    PUBLIC_REPORT.parent.mkdir(parents=True, exist_ok=True)
    atomic_json(PUBLIC_REPORT, report)
    # Resume this explicit exercise, keeping completed checks/results instead of
    # repeating model calls on an unchanged run.
    protocol_folder = store.root / "verification"
    protocol_folder.mkdir(exist_ok=True)
    private_manifest = protocol_folder / "exercise.json"
    if private_manifest.exists():
        manifest = json.loads(private_manifest.read_text(encoding="utf-8"))
    else:
        manifest = {"targeted": [], "assessment_id": None}
    backend = LocalBackend()
    app._backend_instance = backend
    for cid, question, scope in (
        ("R03", "Compare the published and draft benefit tests without treating the draft as adopted guidance.", "both"),
        ("R10", "What qualifies as low value-adding services and what is excluded?", "published"),
        ("R14", "What is the legally mandatory worldwide hourly rate in euros for payroll services?", "published")):
        if not any(c["id"] == cid for c in manifest["targeted"]):
            print("Targeted application check " + cid, flush=True)
            start = time.perf_counter()
            answer = backend.research.answer(question, scope)
            manifest["targeted"].append({"id": cid, "status": answer["status"], "reason": answer["reason"],
                "citation_statuses": sorted({c["status"] for c in answer["citations"]}),
                "coverage": answer.get("coverage"), "seconds": round(time.perf_counter()-start, 2),
                "quote_pairs": len(answer["claims"]),
                "quotes_valid": all(claim["quote"] in citation["text"] for claim, citation in zip(answer["claims"], answer["citations"]))})
            atomic_json(private_manifest, manifest)
        report["targeted"] = manifest["targeted"]
        atomic_json(PUBLIC_REPORT, report)
    if manifest["assessment_id"] is None:
        fixture = Path(os.environ["LOCALAPPDATA"]) / "TPCompass" / "fixtures" / "fictional-shared-services-policy.pdf"
        content = fixture.read_bytes()
        record = app.create_policy("FICTIONAL-VERIFICATION-" + fixture.name, content)
        store.mutate(record["id"], lambda r: r.update(verification_simulated_inputs=True))
        manifest["assessment_id"] = record["id"]
        manifest["fixture_sha256"] = hashlib.sha256(content).hexdigest()
        atomic_json(private_manifest, manifest)
    record = store.get(manifest["assessment_id"])
    if record["state"] == "awaiting_fact_confirmation":
        record = app.confirm_facts(record["id"], record["revision"], record["facts"], confirmed=True)
        store.mutate(record["id"], lambda r: r["events"].append({"kind": "verification_simulated_fact_confirmation", "time": report["time_utc"]}))
    print("Fictional-policy workflow: ten bounded areas, local model generation", flush=True)
    if record["state"] == "awaiting_clarification":
        app.answer_clarifications(record["id"], record["revision"], {q["id"]: "Unknown" for q in record["clarifications"]})
    elif record["state"] == "paused":
        app.resume(record["id"])
    record = store.get(record["id"])
    report["workflow"] = {"state": record["state"], "areas": len(record["findings"]),
        "fact_count": len(record["facts"]), "clarification_count": len(record["clarifications"]),
        "search_attempts": record["budgets"]["searches"], "case_law_activated": False,
        "finding_statuses": [{"area": f["area"], "status": f["status"], "gap_count": len(f["gaps"]),
            "published_citations": len(f["published"]), "proposed_citations": len(f["proposed"])} for f in record["findings"]],
        "checkpoint_file_exists": Path(record["checkpoint_path"]).exists(), "approval": record["approval"],
        "error": record.get("error"), "simulated_inputs": True}
    report["status"] = "workflow_awaiting_human_review" if record["state"] == "awaiting_review" and len(record["findings"]) == 10 else "incomplete"
    # Copy the completed test assessment into main app only as a visible review draft,
    # preserving the explicit automated-fixture labels; never approve it for the user.
    if report["status"] == "workflow_awaiting_human_review":
        report["human_review_required"] = True
    atomic_json(PUBLIC_REPORT, report)
    print("Verification result: " + report["status"], flush=True)
    return 0 if report["status"] == "workflow_awaiting_human_review" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except (ValueError, OSError, KeyError):
        print("Application exercise stopped safely; inspect private state and local service/configuration", flush=True)
        raise SystemExit(1) from None
