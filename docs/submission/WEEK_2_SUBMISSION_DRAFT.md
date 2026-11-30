<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# TP Compass Week 2 RAG Application

Course submission draft

30 November 2026

## Project overview and objective

I built TP Compass to help an in-house tax manager research intra-group services using identified transfer-pricing sources. It retrieves evidence, returns verifiable quotations and makes gaps visible. My aim was to reduce manual source searching while preserving the distinction between published guidance and a consultation draft. The application is a local research aid; its output still requires professional review.

My scope statement is: TP Compass helps an in-house tax manager answer intra-group-services questions from versioned OECD Chapter VII material in a localhost workspace, targeting 100% verifiable citation provenance and at least 80% fully satisfactory human-scored answers, initially within 180 seconds of active processing. These are project targets, not a claim of achieved legal accuracy or course grading thresholds. The substantive quality target also depends on the mandatory evidence and privacy checks.

I chose the Python and LangGraph build track and used Codex in VS Code to develop the application. I am a beginner working on Windows with a Ryzen 7 5700U and 16 GB RAM. Keeping inference local and avoiding OpenAI API expenditure were binding constraints.

## Knowledge sources and governance

The active research corpus contains two English public documents: published OECD Transfer Pricing Guidelines 2022 Chapter VII and the separately identified 2026 consultation draft on intra-group services. There are 225 verified chunks: 76 published paragraph parts, 107 draft paragraph parts, 41 Annex example parts and one draft-status notice. The publisher is the source authority. The application does not treat the draft as adopted guidance or the OECD material as a complete domestic-law or case-law corpus.

Every passage retains its source ID, version, authority/status, heading, native paragraph, physical PDF pages and original-source URL. Source hashes and versioned namespaces prevent silent mixing of editions. The tested published version is 2022-01-20; the draft snapshot is 2026-06-01-consultation. Their links appear in the references.

Ingestion is repeatable: existing records are fetched and compared before absent records are uploaded, while conflicting data causes a stop. A repeated M2 ingestion uploaded zero additional records and verified all 225 again. Embeddings are cached against the content/model identity. Refresh is manual, with review before ingestion/submission, a weekly development review target and a two-working-day staging target for discovered changes. Those targets do not imply automatic monitoring or a fresh review of external legal developments during document preparation.

Private policies form a separate local input to the Week 3 workflow. Their contents, facts and embeddings are excluded from Pinecone. Other approved chapters, Dutch/supporting sources and verified cases remain staged. Retrieved body evidence does not yet fully cover footnotes.

## RAG architecture

The implemented flow is extraction and cleaning, paragraph-aware chunking, local Qwen embedding, Pinecone dense and BM25 search, reciprocal rank fusion, local cross-encoder reranking, bounded evidence selection, local Qwen quotation selection and deterministic validation. This runs through the normal LangGraph research path and the Research tab, rather than a disconnected demonstration script.

| Layer | Implemented configuration |
|---|---|
| Extraction and chunking | Edition-aware PDF extraction separates consultation boxes and preserves locators. Long paragraphs are split into parts of at most 220 words. |
| Embedding | Local Ollama qwen3-embedding:0.6b, 1,024 dimensions. |
| Search and fusion | Pinecone dense top 12 plus managed BM25 top 12, with the same trusted-source filters; equal reciprocal rank fusion, constant 60. |
| Reranking | Local cross-encoder/ms-marco-MiniLM-L6-v2, Apache-2.0, pinned quantized AVX2 ONNX artifact; CPU only, at most 24 candidates. |
| Final evidence | Top four passages plus up to two trusted references; maximum six chunks and 1,320 source words. |
| Generation | Local Ollama qwen3:4b-instruct, bounded output and one shared repair allowance. |
| Validation | Resolve selected sentence IDs to exact source quotations; check schema, source/version/status, paragraphs, pages and required primary coverage. |

Questions stay local. External retrieval receives only finite generic public research phrases and their permitted locally generated embeddings. This protects privacy but can lose query specificity. Unsupported topics abstain rather than generate a plausible answer. The interface distinguishes exact quotations from interpretation, and incomplete comparisons retain explicit limitations.

## Prompts and AI coding tools

I used Codex to implement small working increments, inspect existing code, write checks and investigate failures. Actual development instructions included:

> Generate local Qwen embeddings and store them in Pinecone.

> Show verifiable citations and clearly state when the retrieved evidence is insufficient.

> Wire the complete flow into the actual LangGraph research path and normal question command. Integrate it fully rather than leaving disconnected demonstration scripts.

These are excerpts from the project conversation, not reconstructed prompts presented as verbatim history. The runtime model receives supplied evidence and allowed sentence/reference IDs. Python reconstructs quotations and rejects invented or invalid support. My instructions and review feedback therefore influenced the source, privacy and validation contracts as well as the interface.

## Evaluation design and results

The 15-question set includes definitions, qualification and exception questions, comparison across editions, a cross-referenced example and two questions the active corpus cannot answer. Expected passages and answer criteria were generated as candidates. Retrieval was scored against native source/paragraph units, while exact quotations and citation metadata were checked separately. Native-unit recall does not measure sentence-level relevance or legal completeness.

| Measurement | Dense M2 baseline | Fixed hybrid run |
|---|---:|---:|
| Questions completed | 15 | 15 |
| Supported quotation outputs | 13 | 12 |
| Generation-validation failures | 0 | 1 |
| Explicit negative abstentions | 2 | 2 |
| Validated quotation/citation pairs | 32 | 35 |
| Complete expected native-unit sets | 8 of 13 answerable cases | 9 of 13 answerable cases |
| Mean candidate native-unit recall | 82.05% | 85.90% |
| Mean active question time | 42.2 seconds | 48.7 seconds |
| Maximum active question time | 54.66 seconds | 101.87 seconds |

These separate recorded runs do not isolate the effect of reranking or establish an overall accuracy improvement. Hybrid had higher observed candidate recall but also a generation-validation failure and higher latency. Its combined retrieval stage averaged 4.687 seconds, including query embedding, both search branches, fusion, reranking and reference selection. All observed question times were below the planning ceiling; this is not a guaranteed service level.

I also compared paragraph-aware and fixed-size chunking on six eligible questions using the same words, 220-word bound, zero overlap, local embedding identity, scope and top-k four, with reference expansion disabled. The strategies produced 19 and 12 chunks respectively. Both achieved 100% candidate native-unit recall on that small subset. No winner or downstream answer-quality improvement follows from that result.

## Failures and amendments

The RAG workflow was tested, outputs were checked and amendments were made. The original failures remain visible. R03 initially selected low-value material or supplied a one-sided benefit-test comparison. Bounded edition-aware evidence and selected-citation coverage checks were added; a later targeted live answer cited published paragraph 7.6 and draft paragraph 7.13 with four valid quote pairs in 35.29 seconds.

R07, R08 and R09 omitted supporting on-call, allocation and pricing-method provisions. Investigation showed that paragraphs 7.18, 7.60 and 7.32 existed in the sealed corpus and historical verified ingestion. Original retrieval pools missed them; later evidence expansion supplied them, but Qwen could still omit their quotation IDs. An initial repair still failed on-call coverage. The subsequent scoped per-paragraph selection slots allowed an exact ID or UNRESOLVED and retained the existing shared repair budget. Final local-Qwen replays covered all configured units, with seven exact pairs in total and one call per case. Those replays used saved retrieval inputs, not fresh cloud recall.

R10 failed output validation in the hybrid baseline. A later targeted live check produced both expected provisions, but that success does not rewrite the original failure or establish its exact cause. The worldwide payroll hourly-rate negative case continued to abstain. Earlier parser, consultation-box, page-mapping and evaluation-accounting defects were also corrected; an interrupted pre-upload attempt remains preserved.

## Human review and lessons

On 30 November, the human reviewer scored all 15 RAG cases 2/2, marked the expected evidence Verified and selected Hybrid baseline as the reviewed output. All review dimensions were marked Satisfactory. The comments said the answers, retrieval and citations met expectations; the later clarification confirmed that interpretation of the ratings.

I report those ratings as the user's expectation-satisfaction judgment, alongside the measured technical results. They do not turn the one-sided/missing-provision answers or R10 failure into technical passes, establish 100% accuracy, or close the project's mandatory gates. The full evaluation table below preserves both records. Original generated expectations and automated result snapshots remain unchanged.

The main lesson was that exact quotations can still be incomplete or poorly selected. Debugging required distinguishing corpus absence, ingestion loss, retrieval misses and quotation-selection omissions. Refusal behavior and source authority needed independent checks. The local CPU constraint also made bounded research, caching and clear progress important. Remaining work includes source-coverage expansion, final evaluation coverage reconciliation, unseen-question testing and resolving differences between user ratings and technical exceptions. Model feasibility work is complete with qualifications; historical unsuccessful tests were retained and not repeated for these documents.

## Demonstration and project assets

The live application runs locally through the existing hidden-key PowerShell launcher. A Week 2 demo can show a published/draft benefit-test question, click through an original citation and show a deliberate insufficient-evidence answer. Application inference uses no OpenAI API, hosted embedding/reranker or paid judge. Ordinary Pinecone usage remains subject to the existing account terms.

- Demo video link: pending recording, five minutes or less.
- GitHub repository: https://github.com/shyampaul11/tp-compass (application source, documentation and sanitized evidence; private workspace and raw local artifacts excluded).
- Supporting records: WEEK_2_EVALUATION_REPORT.md, HYBRID_RESULTS.md, MILESTONE_2_RESULTS.md, PRIMARY_COVERAGE_INVESTIGATION.md and the completed human-review workbook.

This document is a submission draft. Creating it does not publish the repository, share private application data or submit the course form.

<!-- PAGE BREAK -->

## Fifteen question evaluation appendix

This table pairs the frozen hybrid baseline with the separately received 30 November user ratings. Recall is against provisional expected native units. Supported output means exact provenance passed; it does not establish a complete answer. Later targeted fixes do not overwrite these original outcomes.

| Case | Question | Recall | Baseline outcome | User score |
|---|---|---:|---|---:|
| R01 | What is the published OECD benefit test for an intra-group service? | 100.0% | Supported quotation output | 2 |
| R02 | How does the consultation draft define the benefit test? | 100.0% | Supported quotation output | 2 |
| R03 | Compare the published and draft benefit tests without treating the draft as adopted guidance. | 50.0% | One-sided comparison | 2 |
| R04 | What are shareholder activities under the published guidance? | 100.0% | Supported quotation output | 2 |
| R05 | Does duplication always mean that no intra-group service exists? | 100.0% | Supported quotation output | 2 |
| R06 | Are incidental benefits from group membership chargeable services? | 100.0% | Supported quotation output | 2 |
| R07 | When can on-call availability constitute an intra-group service? | 66.7% | Missing 7.18 | 2 |
| R08 | How should low value-adding service costs be allocated using allocation keys? | 50.0% | Missing 7.60 | 2 |
| R09 | Which transfer pricing methods may apply to intra-group services? | 50.0% | Missing 7.32 | 2 |
| R10 | What qualifies as low value-adding services and what is excluded? | 100.0% | Validation failure | 2 |
| R11 | Is a five percent mark-up required for every intra-group service? | 100.0% | Supported quotation output | 2 |
| R12 | What documentation supports the simplified low value-adding services approach? | 100.0% | Supported quotation output | 2 |
| R13 | What does draft paragraph 7.71 say about documentation, and how does its Annex I Example 21 illustrate it? | 100.0% | Supported quotation output | 2 |
| R14 | What is the legally mandatory worldwide hourly rate in euros for payroll services? | N/A | Abstained | 2 |
| R15 | Give the full text of OECD Chapter I paragraph 1.36. | N/A | Abstained | 2 |

The baseline completed 15 operations with zero service errors. R10's validation failure is not a successful abstention. Expected paragraphs, physical pages, answer criteria and complete quotations remain in rag-candidates.json, the evaluation report and the workbook's RAG evidence sheet. User ratings are expectation judgments, not a new measured accuracy percentage.

## References and supporting evidence

The tested sources are [OECD Transfer Pricing Guidelines 2022](https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf), Chapter VII (2022-01-20), and the [2026 consultation draft](https://www.oecd.org/content/dam/oecd/en/events/public-consultations/2026/6/public-consultation-on-taxation--revisions-to-chapter-vii-of-the-oecd-transfer-pricing-guidelines/public-consultation-document-special-considerations-intra-group-services.pdf) (2026-06-01-consultation). The draft is not adopted guidance.

Course requirements are from the supplied October 2026 Week 2 and Week 3 Project Handouts. Detailed evidence is in the supporting reports and received-review snapshot listed above.
