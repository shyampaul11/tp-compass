<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# Milestone 2 actual RAG baseline - 29 November 2026

The corrected live run completed all 15 public candidate questions through Pinecone and the local Ollama/Qwen LangGraph flow. These are application evaluation observations, not repeated feasibility benchmarks, verified gold or a professional tax conclusion. All expectations and substantive human scores remain **awaiting human verification**.

## Observed results

- Primary corpus: 225 public chunks uploaded and fetched/verified in `tpcompass-m2-paragraph-a9a4cd3b2b552cdc`; repeated ingestion uploaded zero and verified 225.
- Source coverage: published 2022 Chapter VII 7.1-7.65 (76 parts); draft 2026 7.1-7.96 (107 parts), Annex Examples 1-21 (41 parts), status notice (one part). Native physical PDF pages, headings, authority/version/hash and original links retained.
- Original M1: all seven vectors, metadata and values verified unchanged before and after in `tpcompass-m1-931c8b324af90cae`.
- Candidate baseline: 15/15 operations completed, zero service errors; 32 source-quotation/citation pairs across 13 supported answers all passed exact normalized-wording and complete local-source metadata/label validation. Two negative cases explicitly abstained; neither was a generation-validation failure.
- Candidate native-passage retrieval: 8/13 positive cases retrieved their complete candidate unit set; macro mean recall 82.05%. This ignores sentence/part completeness and uses unverified expectation sets, so it is not a true legal-relevance accuracy score.
- Supported/insufficient status agreed with all 15 candidate statuses; this is NOT 15 fully satisfactory answers. R03 selection and R13 missing example demonstrate why status/provenance are insufficient.
- Active per-question elapsed time: mean 42.2 seconds, maximum 54.66 seconds (includes the immediate 0-second unsupported-topic abstention). All below the initial 180-second planning ceiling in this run; not a latency guarantee.
- Software: 39 tests passed, Ruff passed, compilation/pip dependency check passed, PowerShell parsed with zero errors. FEASIBILITY_REPORT.md unchanged. Fresh review findings were reproduced and fixed before final upload.

## Per-case diagnostic record

Expected passages and criteria: `evaluations/rag-candidates.json`; human review: `evaluations/HUMAN_REVIEW.md`. Local R01-R15 belong to this M2 dataset, not S05 final coverage-slot numbering.

| Case | Outcome | Candidate native recall | Citation/quote provenance | Seconds |
|---|---|---:|---|---:|
| R01 | supported | 100.0% | Passed | 38.42 |
| R02 | supported | 100.0% | Passed | 44.07 |
| R03 | supported | 100.0% | Passed | 51.66 |
| R04 | supported | 100.0% | Passed | 54.66 |
| R05 | supported | 100.0% | Passed | 45.8 |
| R06 | supported | 100.0% | Passed | 40.65 |
| R07 | supported | 66.7% | Passed | 30.38 |
| R08 | supported | 50.0% | Passed | 54.6 |
| R09 | supported | 50.0% | Passed | 32.36 |
| R10 | supported | 50.0% | Passed | 42.85 |
| R11 | supported | 100.0% | Passed | 49.6 |
| R12 | supported | 100.0% | Passed | 42.44 |
| R13 | supported | 50.0% | Passed | 54.28 |
| R14 | insufficient | N/A | N/A - no claim | 51.19 |
| R15 | insufficient | N/A | N/A - no claim | 0.0 |

## Controlled chunking comparison

| Strategy | Namespace | Chunks | Eligible cases | Mean candidate native recall |
|---|---|---:|---:|---:|
| compare-p | `tpcompass-m2-compare-p-5e435d16083b485a` | 19 | 6 | 100.0% |
| compare-f | `tpcompass-m2-compare-f-f8d709132d2a1c59` | 12 | 6 | 100.0% |

Both strategies used the same public words, 220-word bound, zero overlap, local embedding digest, finite generic queries, scope and top-k 4; cross-reference expansion disabled. Six questions R01/R02/R03/R05/R06/R11 were eligible. Both reached 100% candidate unit recall on this small subset. No winner, significance or complete-source reliability claim follows. Generation/citation/abstention was evaluated on the primary corpus, not as a controlled generation comparison between chunk strategies.

## Actual failures and limitations

- Initial live attempt was deliberately stopped before upload to correct parser/locator/scoring review findings. It verified the index and M1, cached 162 embeddings and ended -1. Its sanitized historical record remains `attempt-1-interrupted.json`; matching cached text was reused.
- R07 retrieved two of three candidate on-call units. R08/R09/R10 retrieved one of two allocation/method/low-value-definition units. R13 retrieved draft 7.71 but missed Annex Example 21; returned quotations from 7.95/7.71 do not answer the requested example. This is an unresolved bounded cross-reference retrieval gap and incomplete-answer behavior, despite supported status.
- R03 retrieved both primary benefit definitions but Qwen selected draft 7.15/7.85 and published 7.54 low-value-services material instead of citing both expected primary definitions. Human review must decide relevance, qualification and completeness. Do not call this a fully satisfactory comparison based on native retrieval or status alone.
- Exact quotations are reconstructed from source sentence IDs; no model legal paraphrase is supplied. Word-bounded parts may clip sentence context. Read complete source paragraphs/footnotes; audit footnotes are not retrieved as body evidence.
- Generic topic projection protects S02 but loses specificity and unsupported topics abstain. Published/draft/both scope is explicit; default published does not infer draft from question wording.
- All 15 expectations remain generated candidates. No verified golden dataset, independent semantic judge, human S05 score or acceptance pass exists. The final suite still needs S05 ambiguity/mixed-activity, jurisdiction/case, cross-document and version-conflict coverage after staged corpus expansion.
- Other approved chapters/Dutch material/cases, policy extraction/assessment, 10 assessment scenarios, SQLite state, dashboard and course submission remain incomplete. Private policy storage encryption was not established by this milestone.
- No fictional policy was opened/embedded/uploaded; no dependency installation, OpenAI call/fallback, hosted embedding, plan change, paid judge or repeated feasibility experiment occurred. Existing ordinary Pinecone usage remains subject to the current plan.

## Reproduction and human review

Use README.md for the exact hidden-prompt PowerShell commands and three manual questions. `-Action run` resumes matching cached vectors/results; do not regenerate unchanged baseline answers just to seek a better result. Changed code/corpus/models/expectations archive mismatched evaluation results. Record human corrections/scores separately in `evaluations/HUMAN_REVIEW.md` so generated candidate preparation cannot overwrite them.

Evidence: `data/chapter-vii/milestone2-run.json`, `evaluation-results.json`, `chunking-comparison.json`, `baseline-summary.json`, `extraction-audit.json`. These contain public research data only. No API key is in the reports.
