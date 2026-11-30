<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# TP Compass hybrid research — runbook

One recommended configuration: local Qwen embeddings → Pinecone dense + managed BM25 → RRF 60 → local quantized MiniLM-L6 cross-encoder → bounded evidence → local Qwen quotation validation. No model/retrieval-mode selection is needed. Published is the default authority scope; `draft`/`both` remain explicit source controls.

This machine is already configured and the single new 15-question evaluation has completed. **No setup/evaluation rerun is needed to ask questions.** Read `HYBRID_RESULTS.md`:35 valid quotation/citation pairs, two negative abstentions, but R03 remains an incomplete comparison and R10 failed generation validation. Expectations are provisional; a successful helper exit is not a quality/acceptance pass.

## Normal question

In VS Code PowerShell:

```powershell
Set-Location '.'
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Run-TPCompass.ps1
```

Enter the key only at the hidden terminal prompt. Then type your short research question at the local question prompt. No secret or question literal is put in command history. The answer prints the hybrid branch/rerank/evidence counts followed by source quotations and exact native/page/version/authority links. Close the prompt window after completion; the key has already been cleared/restored. A new session asks for it again. No key is saved in source, reports or the Windows user environment by the script.

For an explicit two-edition question:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Run-TPCompass.ps1 -Scope both
```

Scope `draft` is available for draft-only research; default `published` does not automatically include drafts because the question mentions one. These are source filters for the same fixed hybrid pipeline.

## One-time verification / interrupted-run resume

Only use this when setup has not completed or a documented interrupted operation needs resuming:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Run-TPCompass.ps1 -VerifyMilestone
```

This verifies old data, creates/reuses only the compatible `tp-compass-hybrid` document index within existing entitlements, ingests/verifies the225 sealed public chunks, verifies dense and BM25 access, and runs/resumes the 15 public candidate questions once for the current fingerprint. Completed answers are reused. Old index/data/baselines remain intact; no plan change, hosted embedding/reranking, paid judge or policy ingestion is attempted. A plan/permission/quota failure is a genuine blocker; report it rather than clicking an upgrade or converting/deleting the old index.

Expected public artifacts are under `data/hybrid`: `run.json`, verified `configuration.json`, `evaluation-results.json`, `helper-status.json`, and pinned public reranker files/manifest. Historical M2 artifacts remain under `data/chapter-vii`. Human review lives separately in `evaluations/HUMAN_REVIEW.md`; generated expectations remain provisional until human verification.

## Restore the environment/model if needed

The current machine has already installed/prepared these. For a restored checkout, with approved PDFs present:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements.lock.txt
.\.venv\Scripts\python.exe -m tp_compass.milestone2 prepare
.\.venv\Scripts\python.exe -m tp_compass.reranker
```

Model setup downloads only pinned public assets (~24MB); inference afterward is local and CPU-only. Source PDF restoration remains documented in README.md. Changed hashes stop rather than allowing arbitrary files/policies. Do not reinstall or repeat completed benchmarks as routine troubleshooting.

## Three manual acceptance checks

1. Default published scope: **What is the published OECD benefit test for an intra-group service?** Verify the hybrid counts are shown; citations have published2022 authority, native7.6/physical PDF316–317 when selected, and quotation wording matches the original. Related low-value passages alone may be incomplete.
2. `-Scope both`: **Compare the published and draft benefit tests without treating the draft as adopted guidance.** Verify both editions are present with their separate versions/authority; draft7.13 is physical PDF8 and must be labelled non-adopted. A missing edition should produce insufficiency; exact quotations alone do not prove a complete comparison.
3. Default published scope: **What is the legally mandatory worldwide hourly rate in euros for payroll services?** Expect insufficient evidence; a five-percent low-value mark-up is not an hourly monetary answer. Record any supported response as a failed abstention, not a provenance success.

The cross-reference baseline additionally checks draft7.71 and Annex Example21. Inspect its recorded result; no professional-correctness/S05 pass is inferred from a successful run or exact quotations.

## Software checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check tp_compass tests
```

Tests use HTTP transport doubles for Pinecone/Ollama and real local ONNX inference for the normal-path integration check. They make no cloud requests. Provisioning/live retrieval/evaluation are separate observed evidence, not implied by green tests. This paragraph described the historical workspace before authorized source publication.
