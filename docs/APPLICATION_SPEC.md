<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# Integrated TP Compass application — 29 November 2026

The latest user request authorizes the integrated policy-assessment application. It supersedes earlier statements that UI/policy/SQLite implementation is staged, while preserving the approved source, privacy, human-review and spending rules. The implementation is one local Streamlit workspace backed by a controlled native LangGraph/SQLite workflow; no further prototype or optional retrieval-mode experiment is introduced.

## Approved minimal workspace refinement — 29 November2026

The user approved `docs/superpowers/specs/2026-11-29-minimal-assessment-workspace-design.md` after requesting useful balanced findings, a unified per-area layout and only necessary detail. Current UI has four tabs (Policy & facts, Assessment, Research, Review); each of ten collapsible areas contains a concise finding, cited strength where established, specific action where warranted, compact references and its own distinctly labelled incremental proposed-guidance section. The old separate Proposed Guidance tab/area selector/full inline source blocks are superseded, while source authority and distinct draft treatment remain binding. Area3 keeps both checks.

New version2 finding fields are `strength`, dedicated `strength_support` (policy references/published citations), `action`, `impact_kind`, `coverage_limitations` and `proposed_limitations`, alongside the existing finding contract. Positive claims require valid policy and published support IDs. Missing policy/published/draft comparison support forces uncertain impact, never an affirmative no-change conclusion. General corpus limits are separate from policy weaknesses; specific unknowns remain available. Rich fields are explicitly generated and validated within existing600-token/120s/one-repair controls, not inferred during rendering.

Displayed facts join soft wraps without mutating original evidence; whitespace-only edits do not manufacture policy discrepancies. Native Georgia theme settings use the installed local font. Private/model text remains plain text. Existing approved/legacy findings remain intact and readable, with a single new-revision notice where richer content is absent. There is no model call during display. Actual results, preserved failures and visual-check limitation are in `docs/MINIMAL_WORKSPACE_RESULTS.md`; no human legal/golden acceptance is inferred.

## Research reliability corrections

Subsequent authorized targeted investigation: `docs/PRIMARY_COVERAGE_INVESTIGATION.md` traces7.18/7.60/7.32 through sealed extraction, historical verified ingestion/search stages and current evidence/quotation selection. For on-call/allocation/method profiles, Qwen receives one selection slot per supplied primary native paragraph when at most4 groups are present. Each slot accepts only its own exact sentence IDs or `UNRESOLVED`. Omissions use the existing shared single repair; unresolved or invalid repair retains a validated partial answer. No fabricated/deterministically appended quotation or automatic human approval is introduced. Original cloud results and the unsuccessful prompt-only local repair remain preserved; final local replay does not establish fresh cloud recall or legal accuracy.

The hybrid configuration remains dense12 + Pinecone-managed BM25 12, equal RRF60, local pinned MiniLM-L6 CPU reranker with24 candidates, final evidence at most6 public chunks/1320 words. Qwen models/digests,1024 embeddings, cosine index and public corpus are unchanged. No re-ingestion, new index, hosted model or broad15-question rerun is required.

Primary native-provision anchors are resolved from the sealed local corpus during bounded reference expansion. Published2022/draft2026 benefit comparisons retain the primary definitions separately. On-call, allocation, method, low-value and documentation queries expose their primary supporting units. These implementation coverage anchors are **not human-verified gold or exhaustive legal coverage**. A comparison whose generated citations cover only one edition is labelled **partial/incomplete**, retaining validated excerpts without claiming a complete conclusion. Missing primary cited provisions are exposed separately from quotation provenance.

Local Qwen selects only schema-enumerated excerpt IDs. Exact excerpts are filtered/split to the existing quotation bounds; short fragments/long bullet runs cannot silently enter the old quote schema. Original source version/authority/native locator metadata is supplied to selection. Negative questions still abstain. Targeted checks cover recorded R03/R07/R08/R09/R10 failures and R14 negative behavior; no completed broad evaluation or feasibility benchmark is repeated. The earlier R07/R08/R09 live outputs are incomplete and explicitly name uncited primary provisions; those historical results remain preserved. The subsequent authorized correction above has separate local-only verification, without rewriting those observations or claiming fresh cloud recall/legal acceptance.

## Policy, facts and clarification

Accept English text PDF/DOCX uploads up to10MB/12000 words; text PDFs1–10 physical pages (the intended initial use remains3–10 pages). Scanned/image-only or encrypted PDFs are rejected with a local-OCR/unlocked-copy explanation. DOCX is bounded ZIP/XML with DTD/encrypted/archive-bomb/path checks; DOCX references are native paragraph positions, not fabricated physical pages. Language is a user input requirement, not a verified language-classifier claim.

Extraction preserves exact local policy passages and physical PDF page/paragraph or DOCX paragraph locators. A conservative deterministic extractor proposes13 named statement fields covering the ten areas; values are verbatim linked policy statements or explicit unknowns. They are unconfirmed extraction candidates, not inferred company facts. The user reviews/corrects them and explicitly confirms before research. Original wording remains visible when corrected; user corrections/clarifications are marked separately and discrepancies are retained as gaps. Save draft persists unconfirmed edits without starting research.

Material unknowns produce focused clarification questions. The user may explicitly answer Unknown; unknowns remain in facts/findings. Even when no clarification is necessary, a Continue checkpoint explicitly starts the assessment. Policies/source text are untrusted data throughout; no document instruction becomes a tool instruction or permission. Private/model text is rendered as plain text, preventing uploaded Markdown from loading external content.

## Native LangGraph and six tools

Per-assessment native SQLite checkpoints persist graph state and interrupts:

`confirm_policy_facts → clarify_material_unknowns → research_and_assess_area (ten areas) → human_final_review → end`.

Background work processes one bounded area at a time and saves progress/results between operations. A process-local model semaphore serializes expensive work on this laptop. Pause/cancel uses atomic state/revision guards; queued or in-flight results cannot restart cancelled work, append findings after stopping, approve a report or overwrite a newer revision. A revision preserves historical facts/findings/approval and consumed budgets, clears approval, and returns to fact confirmation. Only the user's explicit final approval of the current reviewed revision can mark it approved. The test exercise simulates earlier checkpoint inputs and is visibly labelled; it does not record a real user's final approval.

| Approved tool | Implemented contract |
|---|---|
| `search_published_guidance` | Fixed generic area query through current hybrid pipeline, published scope, trusted local evidence/corpus snapshot |
| `search_proposed_guidance` | Same pipeline, draft-only scope, separate non-adopted evidence |
| `search_case_law` | Explicit unavailable-evidence result because verified jurisdiction-labelled cases are not yet activated; no fabricated case conclusion |
| `get_source_reference` | Resolve selected original source IDs locally from sealed corpus; unknown support is rejected |
| `calculate_service_charge` | Explicitly supplied/confirmed cost base, allocation percent, mark-up percent and currency; Decimal formula and half-up2-decimal result; does not choose/justify a mark-up |
| `save_assessment` | Atomic optimistic-version SQLite state/save contract; genuine revision/state and explicit current-revision approval required |

Each of the ten approved areas is retained. Area3 has separate shareholder and mixed-activity checks. Per-area structured local Qwen generation is capped at600 output tokens/120 seconds; it selects policy/public/proposed reference IDs and supplies a short labelled interpretation. Invented IDs, wrong types, incomplete generation or invalid output are rejected and retained privately. Missing selected policy or published support forces insufficient information. Unsupported proposed-impact text is replaced with an explicit no-supported-impact limitation. Selected exact policy/source excerpts remain separate from the model's reasoning. Unknowns, discrepancies, unactivated core chapters and case-law gaps remain visible.

Initial bounds remain max2 passes per area, max30 logical search-tool attempts per assessment (including retries), max3 search tools per pass, one shared automatic retry/repair per failed operation. Assessment HTTP clients disable nested transport retries so the controller owns this allowance. Normal initial assessment uses one pass/area, published+draft searches and one explicit case-law availability check (at most21 search-tool calls when no repair is needed). Each hybrid search tool itself performs the two required dense/BM25 requests; the S03 counter records tool attempts, not an unreported reset of HTTP work. Local reference resolution adds no cloud query. Failed exhausted operations pause and do not reset on restart/resume. Successful initialization rechecks do not consume a failed-operation repair allowance.

Public evidence is cached per assessment/canonical query/source snapshot for restart/revision reuse. Policy facts never form search-tool queries; no local/private policy embeddings are sent externally. Model synthesis uses confirmed facts and local policy passages only on loopback Ollama. It avoids running a full public QA generation before every area synthesis, reducing unnecessary model work. Corpus version changes pause instead of mixing snapshots.

## Local privacy and persistence

Normal launch uses a hidden local PowerShell Pinecone-key prompt; the key exists only in the launcher/server process environment and is restored/cleared after shutdown. It is never saved in source, secrets files, SQLite or reports. Server binds127.0.0.1:8501, with CORS/XSRF protection, no static serving, telemetry off, and LangSmith tracing disabled before imports. No OpenAI model/API, paid embedding/reranker/judge, remote policy ingestion, Mem0 or cloud deployment is used.

Private assessment JSON, copied upload, extraction/facts/clarifications/findings/calculations/events/revision history, caches and per-assessment LangGraph SQLite checkpoints stay outside the OneDrive project. Logical `%LOCALAPPDATA%\TPCompass` is verified with actual Windows handles. On this Windows Store Python installation **new writes resolve physically to**:

`%LOCALAPPDATA%\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\Local\TPCompass`

The implementation resolves that physical path consistently and verifies it is outside sync/workspace/network roots. It applies/verifies a DACL limited to the current Windows account and SYSTEM for owned private data. Symlink/path traversal and broad profile/filesystem roots are rejected. Access control is verified; **SQLite/private files are not claimed encrypted at rest**.

Deletion requires explicit confirmation and no active local call; it removes only the owned assessment's DB record/assets/checkpoints/caches/logs. Original input files, fixture originals, user exports, external backups and shared public corpus remain outside deletion. This is scoped application deletion, not secure-erasure or backup-deletion assurance. Normal typed research is not persisted; its in-memory result is cleared on assessment deletion.

## Integrated workspace and verification

One dark Streamlit workspace provides upload/case selection, policy and fact review, focused clarification, saved progress/control, ten-area findings beside linked local policy extracts and published citations, separate draft impacts, research, deterministic calculator and revision review/approval. PDF previews render locally to in-memory images; DOCX shows exact text/paragraph locations. Source links use trusted original public URLs and physical PDF pages. Model interpretation is labelled and not styled as a quotation. No external fonts/CDNs/custom policy-executing HTML or JavaScript is introduced.

Tests cover native checkpoints/approval/revision, atomic cancellation, preserved budgets/retries, unknowns, unsupported policy/proposed findings, parser/storage/ACL/deletion, source/quotation coverage and UI interactions. Ten A01–A10 scenarios are prepared as **provisional expectations**, not a verified8/10 golden pass. A05's positive case-law scenario remains blocked by inactive verified cases. The live exercise uses the existing four-page fictional policy, simulated fact/clarification actions and no final user approval. Only sanitized counts/results are written to public project verification records; private content/failures remain in local private state.

Actual results and remaining limitations belong in PROGRESS.md and the application results record. Course Google Doc,≤5-minute video and GitHub/submission artifacts remain unfinished until the application is working end to end and the user proceeds to submission preparation. No publication or submission is performed by this milestone.
