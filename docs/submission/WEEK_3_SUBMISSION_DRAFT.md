<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# TP Compass Week 3 Policy Assessment Agent

Course submission draft

30 November 2026

## Project overview and objective

I extended TP Compass from cited research into a controlled policy-assessment workflow for an in-house tax manager. The agent accepts an English policy, proposes linked facts, asks for clarification, researches the approved sources and produces a qualified ten-area draft for human review. It assists manual source searching and policy cross-checking; actual manual time saved has not been measured.

My scope statement is: TP Compass helps an in-house tax manager assess an intra-group-services policy in a local workspace using six bounded tools, persistent state and human fact, clarification and final-review checkpoints, targeting eight of ten fully satisfactory scenarios within approximately 20 minutes of active processing for a small policy. The success target includes evidence/privacy gates, and the timing excludes human pauses. It is not a claim of production reliability or a course grading threshold.

I developed the Python/LangGraph application with Codex in VS Code on Windows. Local Qwen generation and embeddings, Pinecone public-source retrieval, a local CPU reranker and SQLite preserve the approved stack. Streamlit was selected for the integrated local interface. A possible React migration was discussed later and deferred so that I could finish the course submission first.

## End to end workflow

The actual native LangGraph/controller workflow follows these stages:

1. Import an English text PDF or DOCX and preserve exact local passages and source locators.
2. Propose 13 statement fields and stop for the user to confirm or correct facts, including Unknown.
3. Ask focused questions for material missing facts, retain explicit Unknown answers and require Continue before assessment.
4. Research published and proposed guidance separately and assess each of the ten areas with bounded local synthesis.
5. Validate source IDs, policy support, authority and output structure, then save each draft and progress checkpoint.
6. Stop at human final review. Only explicit approval of the displayed current revision can complete approval.

The ten areas are accurate delineation, benefit test, shareholder and mixed activities, duplication, incidental benefits, on-call services, charging mechanisms, pricing and methods, low-value-adding services and documentation. Area 3 retains separate shareholder and mixed-activity checks.

This is a constrained single-agent workflow. State, material unknowns and validation results determine permitted next actions. It is not an unrestricted planner or a claim that several autonomous agents were implemented. The interface has Policy & facts, Assessment, Research and Review tabs. Each assessment area combines supported strengths, a concise finding, an action where warranted, compact citations and a separately labelled proposed-guidance impact.

## Tools state and operating limits

| Tool | Action and control |
|---|---|
| Search published guidance | Read approved public guidance using fixed generic queries and the preserved hybrid pipeline. |
| Search proposed guidance | Read draft-only evidence separately; never treat consultation guidance as adopted. |
| Check case law availability | Return explicit unavailable verified-case evidence until the staged case corpus is activated. |
| Resolve source reference | Resolve exact IDs from sealed local evidence and reject unknown support. |
| Calculate service charge | Compute from explicitly confirmed inputs using Decimal rounding; do not select or justify a mark-up. |
| Save assessment | Save local drafts/checkpoints atomically, retaining revision/state guards and explicit approval requirements. |

Individual SQLite records and native LangGraph checkpoints preserve facts, clarifications, findings, events, research caches, source/model snapshots, consumed budgets and revision history. Background work processes bounded areas and serializes expensive model work on this laptop. Cached public evidence is tied to the query and source snapshot; a changed corpus pauses rather than mixing versions.

Limits include two passes per area, 30 logical search-tool attempts per assessment, three search tools per pass and one shared repair allowance per failed operation. A generation call is bounded at 600 output tokens and 120 seconds. Pause, cancellation, revision checks and optimistic writes prevent stale results from overwriting current state. Resuming does not reset budgets. A new revision invalidates approval and returns to fact confirmation.

## Privacy and human control

Policies, facts, model output, caches and SQLite checkpoints remain in account-restricted LocalAppData physically outside OneDrive. Windows Store Python can redirect writes, so the physical path and current-account/SYSTEM permissions were verified instead of assuming the logical path was sufficient. Encryption at rest is not claimed.

The application binds localhost. Its hidden PowerShell prompt keeps the Pinecone key in the launcher/server process environment; the key is not placed in source files, browser code or reports. External retrieval uses only fixed generic public research phrases. Policy contents, facts, raw questions and private embeddings are excluded from Pinecone. Ollama/Qwen generation and reranking stay local; LangSmith cloud tracing is disabled. Runtime inference introduces no OpenAI API expenditure, hosted embedding/reranking or paid judge.

Humans confirm facts, answer clarifications and decide whether to approve the current revision. Intermediate saving is disclosed local persistence, not approval of conclusions. Confirmed deletion removes app-owned records/copies/checkpoints while preserving original documents, user exports/backups and shared public sources. It is scoped deletion, not a guarantee of secure erasure or backup removal.

## Prompts and development iterations

I used Codex to implement the workflow and investigate failures against the saved evidence. Actual development instructions included:

> Extract facts and show linked policy passages for user confirmation.

> Ask focused clarification questions for material missing facts.

> Provide human review and final approval checkpoints.

> Preserve zero OpenAI expenditure and local generation/reranking.

These excerpts are from the project conversation. The production synthesis instructions also require unknown facts to remain unknown, use only supplied policy/published/draft IDs and keep proposed impacts separate. Structured output and Python validation enforce the contract; prompt wording alone is not treated as sufficient control.

Review feedback led to concrete amendments. The interface now uses unified per-area findings, supported strengths/actions, on-demand evidence and Georgia. Soft PDF line wraps are joined for readable facts without altering original passages. Separate scrolling panes keep the source visible while reviewing later facts, and the user confirmed that correction. Repeated Evidence incomplete labels moved inside expanded areas while specific limitations remain. A section heading is still unnecessarily selected in some fact fields; its substantive body text was accurate in the user's checks, but the extraction issue remains open.

## Workflow evidence and evaluation

Two recorded four-page fictional-policy exercises reached the native final-review checkpoint. Earlier fact/clarification actions were simulated for functional testing and labelled as such; they are not real user approval. Both used actual local Qwen, while the later run reused public caches checked against the sealed sources and rejected cache misses.

| Measurement | Original integrated run | Later workspace run |
|---|---|---|
| Completed areas | 10 | 10 |
| Evidence retrieval | Live preserved Pinecone hybrid pipeline | 20 verified existing public-query caches |
| Search-tool attempts | 21 including unavailable-case check | One local unavailable-case check |
| Operation failures | 0 | 0 |
| Exact source and metadata checks | 60 citation occurrences | 64 citation occurrences |
| Observed active create-to-review time | 925.54 seconds, about 15m26s | 1187.95 seconds, about 19m48s |
| Findings | Nine insufficient information; one potential gap | Ten insufficient information; nine cited strengths and ten actions |
| Final approval in saved record | Null | Null |

These individual runs exclude genuine human waiting and are not a speed comparison or guaranteed completion time. Exact citations do not prove that each interpretation is relevant or complete. The base fixture produced no unknown fact; separate controlled graph tests exercised missing-benefit clarification and explicit Unknown.

Automated checks covered malformed output, invented/missing support, one-repair exhaustion, persistent budgets, stale revisions, cancellation/late results, arithmetic, parsing, private storage and deletion. A draft-only alignment defect was reproduced and fixed so that missing comparison support forces uncertainty. The latest recorded full suite at the workspace milestone passed 116 tests with two Windows symlink-privilege skips. Later UI patches passed all 16 workspace checks; the full suite was not rerun for those patches. These overlapping stage counts are not additive. Positive case-law coverage remains blocked, although correct unavailable-evidence handling was tested. The appendix maps all ten scenarios to evidence and limits.

## Additional policies and human review

Additional local parser compatibility checks were performed. Private document identifiers and per-document metadata are omitted from this public copy; no additional complete assessment runs are claimed.

In the initial manual review, I confirmed the first five fact bodies and found the Benefit test finding supported and useful, then chose to assume the remaining facts/areas worked under time pressure. On 30 November, my workbook assigned 2/2 to A01–A10 because results met expectations. The assessment reviewer/date, comments, review-basis and expectation-check fields were blank. Those ratings are recorded without inventing additional scenario observations or final approval. The unavailable positive case-law scenario and other mandatory-gate limitations remain visible; a maximum user rating does not close those gaps.

## Learnings and remaining submission assets

The main learning was that an agent needs explicit state and recovery behavior around the model. A valid source ID, useful draft or completed background job is not the same as professional acceptance. Controls must survive cancellation, restart and revision, and insufficient evidence must remain visible even when the policy has documented strengths.

The application now works through its human-review endpoint. Remaining product work includes the heading-selection issue, staged source/case coverage, OCR, broader real-user/responsive testing and reconciliation of evaluation coverage with mandatory gates. The seven-page dummy policies have no measured new end-to-end runtime. No comprehensive browser/font/accessibility audit is claimed. The reports retain technical failures and later corrections instead of presenting every historical result as a pass.

For a five-minute-or-less demo, I will show policy import/fact confirmation, a saved assessment with source access, a separately labelled draft impact and the final-review checkpoint. The completed run must be prepared beforehand and disclosed because processing is longer than the recording limit. Error recovery can be explained from the controlled evidence without pretending a failure occurred in a successful live run.

- Demo video link: pending recording, five minutes or less.
- GitHub repository: https://github.com/shyampaul11/tp-compass (application source, documentation and sanitized evidence; private workspace and raw local artifacts excluded).
- Supporting records: WEEK_3_WORKFLOW_EVIDENCE.md, APPLICATION_RESULTS.md, MINIMAL_WORKSPACE_RESULTS.md, assessment-scenarios.json and the received human-review record.

Course requirements are from the supplied October 2026 Week 2 and Week 3 Project Handouts. Detailed evidence is in the supporting reports and received-review snapshot listed above.

This document is a submission draft. It does not approve an assessment, publish private data or submit the course form.

<!-- PAGE BREAK -->

## Ten scenario evidence appendix

The user supplied a score of 2 for each scenario because results met expectations. The evidence and limitations below remain separate from those ratings. Assessment reviewer/date, comments, review basis and expectation-check fields were blank. Ten scored rows do not prove ten additional live policy runs or all mandatory gates.

| Case | Scenario | Actual evidence | Remaining limit | User score |
|---|---|---|---|---:|
| A01 | Documented policy | Two local-model ten-area runs reached final review. | Full substantive acceptance and final approval absent. | 2 |
| A02 | Missing facts | Controlled clarification and explicit Unknown test. | No separate live missing-facts Qwen fixture. | 2 |
| A03 | Shareholder and mixed | Two Area 3 checks and linked-source navigation. | Complete reasoning not established by the rating. | 2 |
| A04 | Published and proposed | Both benefit definitions cited; partial guard tested. | Full legal-change interpretation remains qualified. | 2 |
| A05 | International cases | Correct unavailable-case response exercised. | Positive verified-case coverage is blocked. | 2 |
| A06 | Charge arithmetic | Confirmed inputs produced EUR 262.50; input guards tested. | Arithmetic does not justify the mark-up or charge. | 2 |
| A07 | Invalid model output | Controlled fault injection, shared repair then pause. | Not an observed live failure in the successful run. | 2 |
| A08 | Missing support | Trusted references, support and uncertainty checks. | Inactive core chapters/cases remain unavailable. | 2 |
| A09 | Stop resume revision | Checkpoints, budgets, cancellation and approval guards. | No broader real-user interruption study. | 2 |
| A10 | Privacy and deletion | Physical private path, ACL and scoped deletion checked. | Two privilege skips; no encryption/secure-erasure claim. | 2 |

The original assessment-scenarios.json retains its provisional expectations and null scores as a historical snapshot. Received human ratings are stored separately with their source fingerprint. Automated tests, controlled faults, live model runs and manual checks must not be treated as interchangeable evidence. No unqualified S05 acceptance or final app approval is claimed.

## References and supporting evidence

The tested sources are [OECD Transfer Pricing Guidelines 2022](https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf), Chapter VII (2022-01-20), and the [2026 consultation draft](https://www.oecd.org/content/dam/oecd/en/events/public-consultations/2026/6/public-consultation-on-taxation--revisions-to-chapter-vii-of-the-oecd-transfer-pricing-guidelines/public-consultation-document-special-considerations-intra-group-services.pdf) (2026-06-01-consultation). The draft is not adopted guidance.
