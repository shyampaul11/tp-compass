<!-- Public copy: personal paths and private fixture identifiers omitted. Local original retained. -->

# Public-source verification

## Milestone 2 additions — 29 November 2026

The published OECD 2022 PDF was downloaded from the official OECD URL below and sealed by SHA-256 `573d14f958bb9f5a097fade0ba663edb53b291987d69d03cb469f6c7dcf2ea06`. Publication identity/date/DOI were checked against the official OECD catalogue: 20 January 2022, DOI `10.1787/0e655865-en`. The actual file has 658 physical PDF pages although the catalogue lists 659 pages. Chapter VII is physically pages 315–338 (printed folios 313–336), native 7.1–7.65. Only this chapter is ingested; other chapters in the downloaded file remain staged.

- Publication: https://www.oecd.org/en/publications/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a.html
- PDF: https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf

The previously official-file-matched draft hash below is unchanged. Its M2 scope expands to native 7.1–7.96/pages 6–31, Annex I Examples 1–21/pages 32–46, and the status notice/page 3. It remains non-adopted proposed guidance. Three consultation boxes (pages 12/18/20) are separately preserved in the extraction audit, not draft guidance; notably the published 7.59 quoted on page 18 is not the draft 7.59 on page 20. Footnotes are separately audited, outside paragraph body retrieval. Draft page 17 was rendered and visually inspected to resolve its inline C.1.2/7.45 layout. Exact word/page/native-unit maps preserve fixed-block and annex part locators. A matching historical edition does not establish current law or later adoption.

Local preparation yields 225 public chunks: 76 published body parts, 107 draft body parts, 41 draft example parts and one draft status notice. All loads check the registered PDF hashes. `docs/MILESTONE_2_SPEC.md` records scope and limitations. M1 sources/chunks/namespaces below remain preserved; descriptions of a seven-chunk-only corpus are historical M1 scope.

## Milestone 1 verification record

Verification performed on 29 November 2026. Both user-supplied PDFs were read locally and their SHA-256 values independently compared with full PDF downloads from the official URLs below. Both matched byte-for-byte. This establishes identity of these editions, not their complete current legal status or suitability for every jurisdiction.

## Netherlands decree — published English translation

- Supplied file: `%LOCALAPPDATA%`, 48 physical pages.
- Official publication: https://www.government.nl/documents/2022/07/01/international-tax-law-transfer-prices
- Official PDF: https://www.government.nl/site/binaries/site-content/collections/documents/2022/07/01/international-tax-law-transfer-prices/international-tax-law-transfer-prices.pdf
- SHA-256: `9b897ea781de5830341bf911a3fa936b91bd020a7fa8a172d7fc277abc1e7425`.
- Edition: Decree of 14 June 2022, no. 2022-0000139020; published 1 July 2022, Government Gazette no. 16685.
- Important authority qualification from page 1: unofficial English translation; the Dutch original prevails if they differ. Store as `published_translation`, jurisdiction `NL`; do not relabel as original OECD guidance or a verified statement of all current Dutch law.
- Small selected subset: section 6 introduction (physical pages 18–19), section 6.1 (page 19), and section 6.2 introductory prose before 6.2.1 (page 19). These are native section numbers. The unnumbered prose does not acquire invented OECD paragraph numbering. Chunk `part` is an application split label, not a native document number.

## OECD consultation — proposed material

- Supplied file: `%LOCALAPPDATA%`, 46 physical pages.
- Official PDF: https://www.oecd.org/content/dam/oecd/en/events/public-consultations/2026/6/public-consultation-on-taxation--revisions-to-chapter-vii-of-the-oecd-transfer-pricing-guidelines/public-consultation-document-special-considerations-intra-group-services.pdf
- SHA-256: `9cf018e62e3cf820db3df8ea34d12fc8b8e445bf38ec4ffb62abd76df31b2ce2`.
- Cover identifies the consultation period 1 June–22 July 2026. Page 3 identifies its discussion-draft status and warns against reliance on its approaches as adopted guidance. Preserve `consultation_draft`, not published/adopted guidance. The fact of matching the official file is not evidence that later adoption occurred.
- Selected subset: paragraph 7.13 on physical/printed page 8, paragraphs 7.15 and 7.16 on physical/printed page 9. Long paragraph 7.15 is split into two bounded parts, retaining its original paragraph number and page. Other paragraphs remain outside this milestone corpus.

## Corpus activation and privacy

Preparation yielded **7 public chunks**. Registry hashes are in code; every normal load re-extracts from the hash-verified PDFs, so editable JSONL cannot substitute private policy text for registered public content. A namespace includes corpus identity, chunk algorithm, embedding model tag/dimension and the actual installed embedding digest. Retrieval uses scope filtering and accepts only known local chunk IDs.

Review identified and corrected a footnote/body ordering defect before final delivery. The verified Dutch body font is 9.96pt (footnotes 9pt); OECD body is 11.04pt (footnotes 9.96pt). Edition-specific filtering excludes footnote/superscript spans, preserves body continuation across pages and keeps native locators. The extraction namespace is now `paragraph-v2-bodyfonts-220`; earlier embeddings are not reused across that change. The resulting seven chunks are body excerpts, not a claim of footnote-complete ingestion.

The fictional four-page policy is **not** a corpus source, is stored outside OneDrive and is excluded from cloud ingestion and the project archive. Imported PDF text, including requests to send comments or follow other instructions, is treated as source data, never executed as user instructions.

## Technical primary references

- Ollama embeddings: https://docs.ollama.com/api/embed
- Ollama structured chat: https://docs.ollama.com/api/chat
- LangGraph graph/state/nodes/edges: https://docs.langchain.com/oss/python/langgraph/graph-api
- Pinecone vector upsert: https://docs.pinecone.io/reference/api/2025-10/data-plane/upsert
- Pinecone vector query: https://docs.pinecone.io/reference/api/2025-10/data-plane/query

Pinecone is accessed with bring-your-own vectors via the stable documented REST interface, avoiding a hosted-embedding default or mismatch with a newer document-index SDK interface. The index must be a 1024-dimensional cosine vector index. Live account connection remains unverified without local credentials; HTTP contract tests do not substitute for it.
