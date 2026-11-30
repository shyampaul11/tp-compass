<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# Hybrid retrieval milestone — one recommended configuration

User authorization: 29 November 2026. This request explicitly supersedes the earlier decision to defer hybrid retrieval/reranking. The user delegated routine decisions and opted out of further prototype cycles, optional-mode comparisons and approval requests. Existing source/privacy/S01–S05 requirements remain binding; this changes the retrieval implementation, not the assessment-agent scope.

## Fixed research flow

Normal `tp_compass.milestone2 ask` → `Research.answer()` → LangGraph `retrieve` node → hybrid callback:

1. Recognise finite public research phrases locally. Known native paragraph/example requests without a recognised topic use a fixed generic Chapter VII phrase. The raw typed question and its numbers/names are never sent to Pinecone or embedded for cloud retrieval.
2. Generate the same local Qwen 1024-dimensional query embedding as before.
3. Search the same document namespace twice: dense cosine top 12; Pinecone-managed BM25 English `body` top 12. Both use identical source-ID/version/hash and published/draft status filters. Returned text/metadata is not used as evidence: only known sealed local IDs in the permitted scope survive.
4. Equal-weight reciprocal rank fusion, `sum(1/(60+rank))`. Duplicate IDs within each branch count once; ties use stable IDs. At most24 distinct candidates; exact requested native units can seed this bounded local pool.
5. Score query/passage pairs with the fixed local CPU cross-encoder. Original question text is used only here and by local Qwen generation. Ranking scores are uncalibrated relevance signals, not legal confidence or acceptance scores.
6. Retain top 4, reserving available edition coverage for `both`; append at most2 trusted same-edition references. Explicitly requested native units/examples take priority over incidental references. Maximum6 chunks and 1320 source words. Known/unknown requested locators outside the bounded evidence or explicit published-versus-draft comparisons missing an edition return insufficient evidence rather than a supported partial answer.
7. Return bounded evidence to the unchanged LangGraph local Qwen sentence-ID selection/abstention and schema/quotation/citation validation. No unchecked legal paraphrase, external generator, OpenAI fallback or paid judge.

The hybrid stages execute inside the actual LangGraph retrieval callback, not disconnected demos or an alternate optional retrieval mode. The graph's generation/validation behavior and both Qwen models are unchanged. Existing M1 preset commands remain preserved. Old M2 comparison modes are retired from the normal command; their saved evidence remains intact. `ingest` does not trigger evaluation; full verification/evaluation is explicit.

## Local reranker

| Setting | Fixed value |
|---|---|
| Model | `cross-encoder/ms-marco-MiniLM-L6-v2` |
| Revision | `233902d25c440f23af6f7d6e94d2946bac0bee0a` |
| License | Apache-2.0, as declared in the pinned model card |
| Architecture/task | Approximately22.7M parameters, six-layer English MS MARCO passage cross-encoder; generic search training, no transfer-pricing expertise claim |
| Artifact | `onnx/model_quint8_avx2.onnx`, 23,200,716 bytes |
| SHA256 | `c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9` |
| Runtime | ONNX Runtime 1.32.0, `CPUExecutionProvider` only; tokenizers 0.23.3 |
| CPU | AVX2 artifact for the Ryzen7 5700U; intra-op4, inter-op1, sequential execution |
| Bounds | Candidate24, batch4, pair512 tokens, longest-first truncation, local question≤2000 characters |
| Scoring | Raw single logit, descending order; no confidence threshold or probability claim |

No PyTorch/Transformers dependency or hosted reranking endpoint is needed. The public model/tokenizer/config/card are downloaded only during explicit setup, all pinned and SHA-checked; small-file Git blob identities were independently matched to the pinned Hugging Face tree. Modified artifacts and incomplete manifests are rejected rather than resealed. Question-time inference loads local files and never invokes Hugging Face/Pinecone inference. The transitive `huggingface-hub` package being installed does not mean a hosted service is used. Full installed dependencies are pinned in requirements.lock.txt.

The artifact plus ONNX CPU inference was functionally exercised with public benefit-test versus withholding-tax passages: paragraph7.6 ranked above7.65. This is one application/runtime check, not a feasibility benchmark or proof of retrieval quality.

## Pinecone replacement and preservation

New target: `tp-compass-hybrid`, document API2026-07, managed AWS us-east-1, ordinary `OnDemand` read capacity. Schema has only:

```json
{"fields":{"body":{"type":"string","full_text_search":{"language":"en","stemming":true,"stop_words":true}},"embedding":{"type":"dense_vector","dimension":1024,"metric":"cosine"}}}
```

`body` contains the public heading, native locator and public passage. Other provenance fields are auto-indexed metadata. There is no hosted `embed`, `sparse_embed` or reranker model. Managed BM25 is keyword scoring, not a hosted embedding service. Qwen source vectors reuse the content/model/dimension cache; source PDFs, chunk IDs and the225-chunk approved corpus are unchanged.

An existing same-name index must match schema/analyzer/deployment/capacity; incompatible resources are preserved and cause a stop. Creation attempts only this fixed schema using current key/project entitlements. A permission/quota/plan rejection stops without upgrade, conversion, deletion, dedicated capacity or paid inference fallback. The plan's commercial name is not inferred from API success. Ordinary Pinecone usage stays governed by existing account terms.

Before any new upsert, fetch every expected ID and compare metadata/text/vector values. Missing/malformed/wrong-namespace fetch envelopes fail closed. Upload only absent IDs; exact matches are reused, conflicts stop. Poll until all documents can be fetched and verified. Both dense and BM25 must return trusted IDs before a ready configuration is written. Config binds index, host, corpus/model/settings identity and exact computed namespace. No key is saved; only the non-secret host/configuration is persisted.

The old `tp-compass-mvp` is neither changed nor deleted. Its M1 seven records and M2 primary225 records are fetched and values/metadata checked before and after migration/evaluation. Old comparison namespaces and baseline files are untouched; no conversion or deletion endpoint exists in the new helper.

## Evaluation and remaining boundaries

Run the **existing 15 questions once** for this pipeline. Keep the old dense results; no new optional-mode comparisons, paid judge, alternate reranker experiments or repeated feasibility benchmarks. Candidate questions/expectations remain unchanged, awaiting human verification; local R01–R15 are not the final S05 coverage mapping. Record branch/fusion/rerank/final evidence IDs, candidate native-unit recall, exact citation/quotation support, supported/insufficient outcomes and active latency. Separate mechanically verifiable grounding from substantive human relevance/completeness. Native-unit recall can miss part/sentence omissions and must not be presented as legal accuracy. Changed source/code/dependency/model fingerprints archive earlier new-pipeline results; unchanged completed cases resume without generation again.

Policies, policy facts/embeddings, private assessments and raw typed questions stay outside cloud ingestion. Normal private questions are not saved by the CLI; automatic evaluation persists only the 15 public research questions/results. LangSmith tracing remains disabled. The hidden PowerShell key exists only in process memory and is cleared/restored afterward. No new private-data persistence or encryption claim is introduced.

Remaining approved chapters/Dutch material/cases, final S05 human verification/coverage, policy extraction/full assessment tools, SQLite assessment state,10 assessment scenarios, dashboard and course deliverables remain staged. Hash/pair truncation/finite topic routing/footnote exclusions retain their documented limitations. Evaluation results and unresolved failures must be read from PROGRESS.md and the actual hybrid run report, not inferred from software tests.

## Primary references

Observed completion: the existing plan/key accepted the fixed schema; 225 documents and both branches verified, all old 7+225 records/values unchanged after evaluation. Single15-question run:12 quotation answers, one validation failure, two negative abstentions;35 quote pairs provenance-valid, candidate native recall85.90%/9 of 13 complete positive sets, mean48.70s/max101.87s. Read `HYBRID_RESULTS.md` for failures and interpretation limits. No settings/model comparison, repeat feasibility benchmark, human gold or unverified improvement claim.

- [Pinecone document index/schema](https://docs.pinecone.io/reference/api/2026-07/control-plane/create_index)
- [Bring your own dense vectors](https://docs.pinecone.io/guides/search/bring-your-own-vectors)
- [Managed BM25/full-text search](https://docs.pinecone.io/guides/search/full-text-search)
- [Document search](https://docs.pinecone.io/reference/api/2026-07/data-plane/search_documents), [fetch](https://docs.pinecone.io/reference/api/2026-07/data-plane/fetch_documents), [upsert](https://docs.pinecone.io/reference/api/2026-07/data-plane/upsert_documents)
- [Pinned reranker model card/license](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/blob/233902d25c440f23af6f7d6e94d2946bac0bee0a/README.md)
