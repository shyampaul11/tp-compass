<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# Launch and use TP Compass

One command from the project folder in VS Code PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Launch-TPCompass.ps1
```

Enter your existing Pinecone key at the **hidden local prompt**, never in chat. Keep the terminal open. Open **http://127.0.0.1:8501**. Press Ctrl+C in the terminal to stop the app and clear/restore the key. No activation, admin shell, model choice or alternative retrieval mode is required. The local Ollama app must be running with the existing approved Qwen models. The hybrid index/model assets are already configured.

Run this in **your own VS Code terminal** (Terminal → New Terminal → PowerShell). The page is served by that running process; closing/stopping it makes the URL unavailable. If the browser reports connection refused/cannot reach this page, restart using the same launch command, enter the key at the hidden prompt and wait for `URL: http://127.0.0.1:8501` before refreshing. A fresh key entry after restart is expected because the key is never saved. A previously successful page check does not mean the server remains running. Do not rerun ingestion or evaluations to repair a stopped local server.

## Beginner walkthrough

1. In the sidebar upload an English text PDF/DOCX. Use fictional/sanitized material for this initial version. The original file stays untouched; its app copy and assessment records go to verified private LocalAppData, outside OneDrive.
2. In **Policy & facts**, inspect the linked exact passages. The facts and source have separate scrollable panes: put the pointer over the facts to scroll through them while the source remains beside you; scroll over the source to read its exact text/PDF preview. Select a fact's reference to change the displayed passage. PDF links select physical-page previews; DOCX uses paragraphs without pretending to know printed pages. Correct proposed statements or enter Unknown. **Save draft** does not confirm anything or start research. Check the explicit fact-confirmation box, then **Confirm facts**.
3. Answer focused material clarification questions or leave **Unknown**. Even an empty clarification list requires **Continue and start assessment**. No model can confirm facts for you.
4. Watch **Assessment** progress: ten areas, current phase/pass, persisted search attempts and elapsed time. CPU inference can take minutes; the earlier research mean48.7s/maximum101.9s is not an assessment ETA. You can pause/cancel; an active call may take up to the existing timeout to stop applying results. Resume does not reset budgets. Do not repeatedly click Start.
5. Expand each area in **Assessment**. Review its documented strength where supported, concise finding and action. Open **Information needed** for specific missing facts. Compact policy/OECD paragraph buttons open one **Evidence** panel; **Close evidence** returns to the full-width assessment. Full original passages/PDFs remain available there. Area3 retains separate shareholder/mixed checks. Open **Proposed-guidance impact** inside the same area for incremental draft implications, clearly labelled not adopted. Shared corpus limits appear under **Assessment scope**; specific uncertainty remains visible where relevant.
6. **Review** the current revision. The calculator requires all supplied inputs and your explicit confirmation; its formula does not justify a mark-up. The approval checkbox/button applies only to the displayed current revision. A new revision returns to fact confirmation and invalidates prior approval, preserving history/budgets. The app never automatically approves a final assessment.
7. To remove an assessment use the sidebar's explicit deletion confirmation. Wait for cancellation/in-flight work to stop first. Deletion covers app-owned records/copies/checkpoints, not the original policy, user exports/backups or shared public sources.

The clearly named **FICTIONAL-VERIFICATION** draft, if present, contains simulated checkpoint inputs for the automated exercise. It is not a real user's fact/final approval. Review the simulated inputs and all outputs yourself; no human-verified legal accuracy is implied.

For the approved minimal design, select the newer **a local fictional test document** example. It has ten new-format findings, nine strength fields with policy/published references and ten actions, and is awaiting real human review. All overall conclusions still require more information; positive policy features do not establish implementation or compliance. Its earlier fact/clarification actions are labelled simulated. The run used sealed cached public evidence and actual local Qwen, with zero cloud calls. See `MINIMAL_WORKSPACE_RESULTS.md` for actual evidence and limits.

Older reports remain intact. If a saved assessment predates the richer content, one notice explains how to create a new revision in **Review**. Regeneration requires the normal fact/clarification checkpoints, preserves consumed budgets and does not run merely because you open a page. The standalone Proposed Guidance tab is replaced by in-area disclosures. Restart the app after this update to load both code and native Georgia settings.

The completed example is already in the case chooser: ten saved areas, nine insufficient-information findings and one potential gap, awaiting your review. The observed run took15m26s with21 search-tool attempts. This is one fictional run, not a guarantee. Its base fixture left no extraction field unknown; a separate controlled test exercised focused missing-fact clarification. See `APPLICATION_RESULTS.md` for the distinction.

## Research checks

Use the Research tab with the same fixed hybrid pipeline. The workspace defaults to Both so comparisons can use both editions; select Published or Draft for a single-authority question. The older CLI defaults to Published. Check that the primary definitions retain their own edition/version/status, and that one-sided/uncited support is explicitly **partial/incomplete**. A universal mandatory payroll hourly rate or missing Chapter I text should still abstain. Exact quotations do not prove relevance, completeness or correctness of model interpretation.

Three manual questions (already targeted once; you can inspect the current output rather than regenerate them):

Follow-up correction: `PRIMARY_COVERAGE_INVESTIGATION.md` records that the later local-Qwen replay now cites all expected on-call/allocation/method provisions. The descriptions below preserve the earlier live partial outputs. Restart the app to load the corrected paragraph-slot selector; this does not automatically rewrite saved outputs or approved assessments. Current cloud retrieval has not been re-evaluated, and primary-unit coverage still requires human relevance/completeness verification.

1. Both: **Compare the published and draft benefit tests without treating the draft as adopted guidance.** Check2022 paragraph7.6 and draft7.13 with separate authority/version labels. This targeted check supplied both definitions; legal interpretation still needs review.
2. Published: **When can on-call availability constitute an intra-group service?** The latest output is partial:7.16/7.17 are cited,7.18 is explicitly reported uncited. Do not treat it as a complete answer. Allocation and method questions similarly remain partial for7.60/7.32.
3. Published: **What is the legally mandatory worldwide hourly rate in euros for payroll services?** Check insufficient evidence/no invented rate or citation. Five-percent simplified mark-up guidance cannot answer a worldwide monetary-rate question.

## Private storage and recovery

The physical Store-Python path here is `%LOCALAPPDATA%\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\Local\TPCompass`. The application verifies the actual path and Windows account/SYSTEM ACLs rather than assuming the logical path is correct. SQLite is access restricted, not claimed encrypted. Close the app before backing up or moving these files. Do not copy private assessments into the OneDrive project or a repository.

On restart the case chooser loads saved state and native SQLite checkpoints. Fix a missing local service/configuration before resuming. If an operation has exhausted its allowed repair or an area/search budget is exhausted, the app pauses; repeated Resume does not grant a new budget. Review the recorded failure and use an explicit revised assessment where appropriate; increasing approved operating limits is a user decision.

## Verification and remaining work

`evaluations/assessment-scenarios.json` prepares A01–A10 with null human scores/provisional expectations. `docs/APPLICATION_SPEC.md`, PROGRESS.md and the actual application verification report distinguish automated gate checks from human source/assessment scoring. Do not rerun the broad RAG suite or completed feasibility experiments as routine troubleshooting. Course documents/video/GitHub publication/submission are still remaining work. Verified case law, remaining core chapters/Dutch coverage, OCR and human golden-data acceptance remain explicit limitations.

For a restored environment only (not normal launch):

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements.lock.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check tp_compass tests app.py
```
