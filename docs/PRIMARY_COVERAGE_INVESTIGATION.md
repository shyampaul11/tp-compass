<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# On-call, allocation and pricing-method partial answers

29 November2026. This is a source/retrieval/quotation-selection investigation, not a legal opinion or human-verified golden evaluation. The latest user explicitly authorizes corrections within existing scope. No new sources, Pinecone/paid API calls, re-ingestion, hosted inference or broad evaluation are used.

## Findings from preserved evidence

All three expected paragraphs exist in the approved published OECD2022 PDF and survived extraction/chunking. They share published source ID `oecd-ch7-published-2022`, version `2022-01-20`, SHA256 `573d14f958bb9f5a097fade0ba663edb53b291987d69d03cb469f6c7dcf2ea06`. `chapter_vii.extract` checks that hash before reading and checks complete7.1–7.65 native coverage. The freshly extracted225-chunk corpus exactly matches the saved ingestion manifest, including text, identifiers, headings, paragraph/word maps and physical pages.

| Question | Expected paragraph | Sealed chunk ID | Physical PDF pages | Words | Approved source |
|---|---|---|---|---:|---|
|R07 on-call services|7.18|`6f75905ed71f77b7877c2bd8cf12d8d5`|321|79|[OECD2022 PDF, page321](https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf#page=321)|
|R08 allocation keys|7.60|`b7a32b4a250b09ce0d0c7e9d70470dd7`|335–336|207|[OECD2022 PDF, page335](https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf#page=335)|
|R09 pricing methods|7.32|`39c8a72b813db8930b402188aef14326`|325|160|[OECD2022 PDF, page325](https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf#page=325)|

The saved `data/hybrid/run.json` records225 documents uploaded and fetched/verified in `tpcompass-m2-hybrid-v1-ead7730efadd0812`. Those225 manifest records match the current sealed extraction exactly. This supports successful historical ingestion, not a fresh assertion about the present cloud index: the index was deliberately not contacted in this investigation.

| Case | Absent from approved corpus? | Lost in saved ingestion? | Original saved retrieval | Later saved application answer | Current offline final-evidence replay |
|---|---|---|---|---|---|
|R07/7.18|No|No evidence of loss; included in verified225|Absent from dense12, BM2512, RRF, reranked pool and final evidence|Cites7.16/7.17; correctly partial for uncited7.18|7.16/7.17/7.18 all present;4 chunks/607 words|
|R08/7.60|No|No evidence of loss; included in verified225|Absent from both branches and all later stages|Quotes7.59; correctly partial for uncited7.60|Both7.59 parts and7.60 present;6 chunks/960 words|
|R09/7.32|No|No evidence of loss; included in verified225|Absent from both branches and all later stages|Quotes7.31; correctly partial for uncited7.32|Both7.31 parts and7.32 present;4 chunks/441 words|

Original stage IDs are in `data/hybrid/evaluation-results.json`; later observed partial statuses/cited units/warnings are in `data/application/targeted-R07.json`, `targeted-R08.json`, `targeted-R09.json`. They are preserved. The later UI records did not save full retrieval inputs/stages, so it would be inaccurate to call those inputs directly observed. Current code analysis and deterministic replay of the saved original rerank order establish that local primary-reference expansion supplies all three missing provisions now. Those replayed handoffs remain within the existing6-chunk/1320-word bound.

Thus the original defect was a retrieval miss, not a missing source or extraction failure. The subsequent partial answers expose a second bottleneck: Qwen can omit supplied primary provisions when selecting quotation IDs. A controlled regression through the real `Research.answer`/LangGraph path reproduced that omission: valid but incomplete quotations returned after one selection attempt, without using the existing repair allowance.

## Smallest appropriate correction

Keep the approved corpus, existing vector records, dense/BM25 limits, RRF, reranker and local reference expansion unchanged. No re-ingestion or larger candidate/evidence window is justified by this evidence.

For the three affected topic profiles only:

1. Supply explicit primary native-paragraph groups and their selectable exact sentence IDs to local Qwen. For at most four groups, the response schema allocates one slot per native source/paragraph, whose enum contains only that group's sentence IDs plus `UNRESOLVED`. Multiple chunk parts of one paragraph remain one native unit; repeated7.17 selections cannot occupy7.18's slot. Clarify the existing upper bound of four selections; the old prose said1–3 while the schema already allowed4. Select relevant sentences; use `UNRESOLVED` rather than fill a slot with irrelevant text. Larger group sets retain the bounded flat selection and incomplete-coverage guard.
2. Validate selected source/paragraph coverage after normal citation/quotation validation. If all required support was supplied, but selection omitted some, consume the existing single repair allowance and identify the omissions. Coverage and schema failures share the same two total attempts; there is no additional retry loop.
3. Retain the best provenance-valid partial answer if repair remains incomplete or invalid. Do not append unselected quotations to manufacture coverage. If a required paragraph was not supplied, or the number of units exceeds the four-quotation bound, do not attempt an impossible coverage repair. Explicit model insufficiency still abstains immediately. The existing final coverage guard labels incomplete answers partial and names missing provisions.

Code path: `milestone2.Research.answer` determines the scoped primary keys → `workflow.run` retrieves supplied evidence and validates/repairs selected quotations → `services.Ollama.generate` builds grouped sentence-ID instructions → `coverage.enforce_answer` retains explicit incompleteness and human-review qualification. Citation aliases reconstruct exact sealed text. Both the normal CLI and integrated workspace call this path. The policy-assessment synthesis path and saved assessment approvals are not rewritten.

## Verification and its limits

Test-first reproduction:5 targeted failures/2 passes before the initial correction; missing primary selections returned without repair. The initial prompt/repair correction passed104 tests/2 skips but actual local Qwen still omitted7.18. This unsuccessful result is preserved, not counted as a complete answer. It justified the stricter per-paragraph schema; two new schema assertions failed before that change. The focused suite now also checks an explicit unresolved slot and rejection of another paragraph's ID. Final full counts and actual model results are recorded below and in PROGRESS.md. The skipped Windows privilege-dependent symlink cases remain skipped, not passed.

The initial actual local-Qwen replay is preserved in `data/application/primary-coverage-investigation.json`. On-call remained partial after2 attempts/77.76s; allocation cited both units after2 attempts/101.71s; methods cited both after2 attempts/80.69s. All quotations were exact; those timings are not a current cloud performance comparison. Final slot-schema results belong separately in `data/application/primary-coverage-slot-verification.json` and the latest PROGRESS.md entry. Each replay uses the saved original search/reranker order, current sealed final-evidence selection and the actual normal `Research.answer`/LangGraph/Qwen generation path. Retrieval is offline; no new Pinecone request or embedding/reranking benchmark is run. Generation uses the existing model/digest,600-token/120s call limits and at most one shared repair. Report latency as local generation/validation time with replayed retrieval, not current live cloud end-to-end performance.

Final actual local-Qwen verification completed:

| Case | Cited native paragraphs | Exact quote/citation pairs | Model attempts | Local replay seconds | Mechanical result |
|---|---|---:|---:|---:|---|
|R07|7.16,7.17,7.18|3|1|45.62|All configured primary units cited|
|R08|7.59,7.60|2|1|62.68|All configured primary units cited|
|R09|7.31,7.32|2|1|37.32|All configured primary units cited|

All7 quote/citation pairs exactly match the sealed text. No repair was needed with the final slot schema. Final suite: **105 passed,2 skipped in48.93s**; final focused10 tests pass, including fully unresolved abstention; Ruff/type checks pass. Original hybrid/application reports, ingestion manifest, feasibility report and the unsuccessful initial local replay were checked unchanged by SHA256. No paid/external API call was made.

Native paragraph presence establishes mechanical coverage, not all relevant sentences/qualifications or legal completeness. Expected anchors remain provisional and require human source verification. Exact quotes do not independently establish relevance, jurisdictional application or a correct professional conclusion. Preserve any remaining partial/insufficient outcomes and all previous failures. This correction does not rewrite or approve saved assessments; no facts, findings, golden scores or human approval are manufactured. The omitted records' hypothetical ranks/scores outside the original search pools were not saved, so the original miss cannot be attributed more precisely to semantic ranking versus keyword ranking. Current cloud recall/index contents remain untested by design.

Restart the running application after this code change (Ctrl+C, then the existing `scripts/Launch-TPCompass.ps1` command and hidden local key prompt). Do not rerun ingestion, completed broad evaluations or feasibility tests to load the correction. Earlier saved assessment/research records remain historical; a restart does not retroactively rewrite them.
