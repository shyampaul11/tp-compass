# TP Compass — feasibility report

> Recovery status: reconstructed on 29 November 2026 from the available conversation and retrieved prior-context summaries. This is not a verbatim export of the full discussion. Confirmed decisions, prior reported results, recommendations and unresolved details are identified separately. Do not treat missing details as newly approved decisions.

## Conclusion
Prior discussion reported feasibility testing complete with qualifications. Generation direction approved under Q16 on 29 November 2026: `qwen3:4b-instruct`; embeddings: `qwen3-embedding:0.6b`, 1,024 dimensions. This demonstrates a plausible local learning project, not reliable autonomous professional assessment. No tests were rerun for this handover or the Q16 approval update. Approval leaves the recorded results and qualifications unchanged. Recorded OpenAI API expenditure: €0.

## Hardware
AMD Ryzen 7 5700U, 8 cores/16 threads; 16 GB RAM; integrated AMD Radeon, 496 MB dedicated and approximately 7.7 GB shared graphics memory. CPU-first inference. Actual available RAM, model quantization, context settings, Ollama version and exact model digests were not recovered.

## Recovered results, including unsuccessful tests
| Test/result | Reported measurement | Outcome and qualification |
|---|---|---|
| Local API/inference | No exact timing recovered | Passed operationally |
| Original `qwen3:4b` generation | 32.96 s, 333 tokens, 10.14 tokens/s | Local generation worked |
| Original structured JSON | 14.8 s, 74 tokens, 10.08 tokens/s reported | Structured extraction worked in that run; no general schema guarantee |
| Original grounded reasoning | Detailed record unavailable | Passed with qualification |
| Original native research-tool selection | Exact timing unavailable | Tool selected; reasoning leaked |
| Local embeddings | 1.23 s, 1,024 dimensions | Passed |
| Semantic retrieval | B: 0.5402; A: 0.4624 | B initially ranked over A; relevance concern retained |
| Retrieval refinement | A: 0.5558, ranked first | Improvement observed; not a full retrieval benchmark |
| Original multi-source Test 9 | 87.15 s, 700-token cap | Truncated and technically failed |
| Original thinking suppression | Exact prompt/settings unavailable | Failed to suppress reasoning as intended |
| Instruct short ungrounded answer | 8.46 s, 54 tokens, stop | Operational success but technically inaccurate: misstated taxable supply and omitted independent-enterprise test |
| Instruct grounded benefit-test, Test 10 | 11.41 s, 86 tokens, stop; 7/7 criteria | Passed that grounded test |
| Instruct JSON extraction | 8.37 s, 74 tokens | `provider_country` returned as an array rather than required scalar; schema defect |
| Instruct complete calculator cycle, Test 12 | €500,000 + 5% = €525,000 | Complete tool cycle passed; arithmetic only |
| Test 13 | Exact timing/output unavailable | Operational partial pass; definitive/unsupported conclusions remained |

## Aggregate reporting caveat
A retrieved earlier summary reported “11/11 tests; 8 passed, 3 qualified.” The same recovered material refers to Tests 9, 10, 12 and 13 and additional failed runs. The denominator and final grouping cannot be reconciled without the full test log. Preserve both statements; do not infer an 8/13 success rate or claim all tests passed. Rows above are recovered observations, not a reconstructed sequential test register.

## Rationale and implications
The Instruct variant produced shorter responses and completed a calculator cycle, supporting its preference over the original model. Grounding materially improved the tested benefit-test answer. However, the ungrounded answer, schema mismatch, truncated multi-source run and unsupported Test 13 conclusions show why source grounding alone is insufficient.

Design implications from the prior feasibility conclusion: focused LangGraph tasks, explicit schemas and validation, deterministic calculations, multiple retrieved passages and human review. Roughly ten generated tokens per second makes long multi-stage runs slow on this laptop. Full-corpus ingestion, Pinecone integration, long-context performance, persistence and end-to-end assessments are not established by these isolated tests.

## Evidence still to recover
Original prompts/responses, model manifests, quantization/context parameters, all numbered test logs, stop reasons where missing, memory/load measurements and final acceptance criteria. Never replace missing values with estimates labelled as measurements.
