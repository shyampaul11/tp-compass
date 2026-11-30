# TP Compass

A local research and policy-assessment assistant for intra-group services. Built with Python, Streamlit, LangGraph, Pinecone and local Ollama/Qwen. Published guidance and consultation drafts remain distinctly labelled; facts and final assessments require human confirmation.

## What works

- Import an English text PDF/DOCX and check extracted facts against linked passages.
- Answer focused clarifications, assess ten areas and review cited strengths, findings, actions and missing information.
- Research approved public Chapter VII sources using local Qwen embeddings, Pinecone dense and managed BM25 retrieval, reciprocal rank fusion, a local CPU cross-encoder and bounded local Qwen generation.
- Validate exact quotations and citation provenance, report incomplete coverage and abstain when evidence is insufficient.
- Keep policy documents, facts, assessment output, SQLite checkpoints and approval state local.

The interface has four tabs: Policy & facts, Assessment, Research and Review. Proposed-guidance impacts appear separately within each assessment area. The research index does not contain policies or policy-derived embeddings.

## Run locally

This repository stores source code. It does not host a working application, and GitHub Pages cannot run its Python backend or local models.

In PowerShell from your checkout:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.lock.txt
```

Ollama must be installed and running with `qwen3:4b-instruct` and `qwen3-embedding:0.6b`. You also need the exact approved public PDFs, prepared trusted corpus, pinned local reranker and a compatible Pinecone document index. These are deliberately excluded from Git. See [setup prerequisites](docs/SETUP.md) and the [hybrid runbook](docs/HYBRID_RUNBOOK.md). A fresh checkout has not been independently provisioned by publishing this repository.

Once those prerequisites are configured:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Launch-TPCompass.ps1
```

Enter your Pinecone key only at the hidden local prompt. Keep the terminal open and visit **http://127.0.0.1:8501**. See the [application walkthrough](docs/APPLICATION_RUNBOOK.md).

## Privacy and spending

Private workspace files stay outside synchronized folders, with account-restricted local storage. Only approved public-source material and finite generic public research queries go to Pinecone. Local generation and reranking use no hosted inference service. OpenAI API expenditure is zero; there is no OpenAI fallback or paid judge evaluation. Storage encryption is not claimed.

Credentials, policies, raw datasets/results, source PDFs, model weights, private workspaces, completed review workbooks and generated documents are excluded. This public copy also omits personal paths, internal handover records and private fixture identifiers from its documentation. Local originals are retained separately.

## Verification and limitations

Before publication, the original configured workspace passed **118 tests with two Windows privilege-dependent skips**, and Ruff passed. Public code is copied without application changes; those results are not a fresh-clone provisioning test.

The one recorded 15-question hybrid baseline includes **12 quotation answers, one generation-validation failure and two abstentions**. Candidate native recall was 85.90%; mean latency was 48.7 seconds and maximum latency 101.9 seconds. These are historical observations, not verified improvements or guaranteed performance. Later targeted corrections and local replays remain distinguished from fresh live retrieval. Human expectation scores do not erase technical failures or establish legal completeness, a verified golden dataset or final assessment approval.

Case law and remaining core chapters are staged. OCR is not implemented. Local inference is slow, and assessment output requires professional review. See [hybrid results](docs/HYBRID_RESULTS.md), [coverage investigation](docs/PRIMARY_COVERAGE_INVESTIGATION.md) and [historical feasibility qualifications](FEASIBILITY_REPORT.md).

## Course drafts and evaluation definitions

- [Week 2 RAG submission draft](docs/submission/WEEK_2_SUBMISSION_DRAFT.md)
- [Week 3 agent workflow submission draft](docs/submission/WEEK_3_SUBMISSION_DRAFT.md)
- [Candidate RAG review guide](evaluations/README.md)
- [Assessment scenario definitions](evaluations/assessment-scenarios.json)

Course documents remain drafts. Demo recordings and final course submission remain separate tasks. Raw run artifacts referenced in historical reports are local-only and are not bundled here. No software licence has been selected.
