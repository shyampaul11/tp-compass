<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# Hybrid retrieval actual results - 29 November 2026

One complete fixed pipeline is integrated into the normal question command and LangGraph retrieval callback. The single new 15-question evaluation completed. Integration success does not mean every answer passed or that hybrid retrieval improved legal accuracy. Expectations are still **provisional, awaiting human verification**; all human S05 scores remain unset.

## Verified integration

- New index `tp-compass-hybrid`, host `tp-compass-hybrid-7ydv6i5.svc.aped-4627-b74a.pinecone.io`, created using the existing key/project entitlements, managed AWS us-east-1 OnDemand. No account-plan name, free-usage guarantee or plan upgrade is inferred. No hosted embedding/reranker or paid judge enabled.
- All 225 sealed public documents uploaded and fetched/verified in `tpcompass-m2-hybrid-v1-ead7730efadd0812`; source body/heading/paragraph metadata and locally generated 1024-dimensional Qwen vectors matched. Both dense and managed BM25 probes returned12 trusted IDs.
- Old `tp-compass-mvp` preserved: M1 seven and M2 primary225 IDs/metadata/vector values matched before, after ingestion and after the evaluation. Old namespaces/comparison results/dense baseline files were not changed.
- Fixed retrieval: dense 12 + BM25 12, identical source/version/hash/status filters, equal RRF 60, max 24 local MiniLM-L6 AVX2 ONNX CPU candidates, top 4 + up to2 trusted references, max 6 chunks/1320 source words. Raw question only local; both cloud branches use finite generic public phrases. Normal answer prints hybrid counts.
- Model `cross-encoder/ms-marco-MiniLM-L6-v2`, Apache2.0, revision233902d25c440f23af6f7d6e94d2946bac0bee0a, quantized23,200,716-byte AVX2 artifact. CPUExecutionProvider,4/1 threads, batch4,512 tokens per pair. Artifact/tokenizer/config/card checksums pinned; no model network access during questions.
- Existing Qwen generation and embedding models unchanged; source embeddings reused the existing validated cache. No fictional policy opened/embedded/uploaded, OpenAI call, hosted inference, optional-mode experiment or repeated feasibility benchmark.

## Actual quality and latency

- Fifteen operations completed, zero service errors. 12 supported quotation answers, one generation-validation failure (R10) after the existing one-repair allowance, and two explicit negative-case abstentions. A validation failure is not a successful abstention.
- 35 quotation/citation pairs across supported answers passed exact normalized-wording and trusted source/authority/version/page/label provenance checks. This does not validate semantic completeness or the correctness of each quotation choice.
- Complete candidate native-unit coverage in 9/13 answerable questions; macro mean candidate native recall 85.90%. No human accuracy or >=12/15 acceptance score is inferred. Native units ignore sentence/part completeness and expected sets may omit valid alternatives.
- Candidate supported/insufficient status matched 14/15. Status matching is not a fully satisfactory-answer score.
- Active per-question time mean 48.7s, maximum 101.87s; mean combined retrieval stage 4.687s over questions that entered retrieval. Includes the immediate unsupported-topic negative abstention in the overall mean. Combined retrieval includes local query embedding, both cloud branches, RRF, local reranking and reference selection; it is not an isolated reranker benchmark. All observed questions remained below the 180s planning ceiling; not a latency guarantee.

| Case | Outcome | Candidate native recall | Quote/citation provenance | Seconds |
|---|---|---:|---|---:|
| R01 | supported | 100.0% | Passed | 52.33 |
| R02 | supported | 100.0% | Passed | 42.65 |
| R03 | supported | 50.0% | Passed | 55.19 |
| R04 | supported | 100.0% | Passed | 47.34 |
| R05 | supported | 100.0% | Passed | 43.77 |
| R06 | supported | 100.0% | Passed | 49.99 |
| R07 | supported | 66.7% | Passed | 47.33 |
| R08 | supported | 50.0% | Passed | 64.9 |
| R09 | supported | 50.0% | Passed | 39.57 |
| R10 | generation_validation_failure | 100.0% | Failed output validation | 101.87 |
| R11 | supported | 100.0% | Passed | 50.47 |
| R12 | supported | 100.0% | Passed | 55.65 |
| R13 | supported | 100.0% | Passed | 53.07 |
| R14 | insufficient | N/A | N/A (abstained) | 26.35 |
| R15 | insufficient | N/A | N/A (abstained) | 0.01 |

## Recorded failures and stage diagnosis

No settings or models were tuned and no completed cases were regenerated after observing these results. This preserves the requested one-run baseline.

| Case | Dense native recall | BM25 native recall | Fused pool native recall | Final evidence native recall |
|---|---:|---:|---:|---:|
| R03 | 100.0% | 100.0% | 100.0% | 50.0% |
| R07 | 66.7% | 66.7% | 66.7% | 66.7% |
| R08 | 50.0% | 50.0% | 50.0% | 50.0% |
| R09 | 50.0% | 50.0% | 50.0% | 50.0% |

- R03: both expected primary definitions were available in dense/BM25/fused candidates, but only one remained in final evidence after local reranking/bounded selection. The generated answer cited draft7.19/7.13 only, despite a published passage in context. This is an incomplete one-sided comparison, not a successful substantive answer. Authority coverage in context is not the same as balanced citations in the answer.
- R07: one of three candidate on-call units absent from both branch pools. R08/R09: one of two allocation/method units absent from both pools. Fusion cannot recover missing branch candidates. Finite generic projection, top-k and context limits remain relevance limitations; this run establishes no universally better strategy.
- R10: all candidate native evidence was available but no valid answer survived the existing output validation and one repair. Recorded reason is output-validation failure; exact underlying model failure is not inferred from the generic error. Do not relax validation or count this as appropriate negative-case abstention.
- R13: draft7.71 and Annex I Example21 were retained in final evidence (all explicit requested parts). Native-unit coverage passed; quotation choice, qualifications and complete explanation still require human review.
- R14 and R15: explicit insufficient outcomes, not validation failures; no invented universal payroll hourly rate or missing Chapter I text was supplied.
- Gold remains unverified. The final S05 coverage still needs jurisdiction/case, mixed-activity ambiguity, cross-document and version-conflict reconciliation as staged sources are expanded. Policies/full agent/SQLite state/dashboard/10 assessment scenarios/course deliverables remain later work.

## Software verification and preservation

- 57 tests passed, Ruff clean, compilation and pip check passed; PowerShell parse zero errors. Fresh review findings were reproduced red then corrected before provisioning: malformed/wrong-namespace fetch no-write guard, ingest/no-evaluation semantics, locator-only routing, comparative scope coverage, fixed deployment/namespace, all model/tokenizer pinning. No known important review finding was ignored.
- Runtime versions: onnxruntime 1.32.0, tokenizers 0.23.3, numpy 2.5.5, langgraph 1.2.24, httpx 0.29.0.
- FEASIBILITY_REPORT.md retained original SHA256 `F2F261AEA11A20272B4D182191975B0A704C81FBFE3E8B1C9364F4A04A00A535`; old feasibility tests/results were not changed or rerun.
- Current code/dependency/model/corpus/expectation fingerprint was verified against the completed report. No source files were changed during this evaluation. No human gold scores or approvals were fabricated.

## Run and review

Use `docs/HYBRID_RUNBOOK.md`: recommended `scripts/Run-TPCompass.ps1` asks for a hidden local key, then a local typed question. Scope published is the default; both is an authority filter for the same fixed pipeline. `-VerifyMilestone` is only setup/interruption resume; unchanged completed evaluation cases are reused. No further approval is needed for routine use already authorized.

Public evidence: `data/hybrid/run.json`, `configuration.json`, `evaluation-results.json`, `summary.json`, `helper-status.json`, and the pinned reranker manifest. Expected source passages/criteria remain `evaluations/rag-candidates.json`; human review notes live separately in `evaluations/HUMAN_REVIEW.md`. No key is in these artifacts.
