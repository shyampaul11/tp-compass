# Setup prerequisites

The normal launch command assumes a configured local environment. Publishing source does not transfer models, sources, a Pinecone index, credentials or private assessments.

1. Install Python 3.12 or later and Ollama. Create `.venv` and install the pinned requirements as shown in README.md.
2. Download the local models:

```powershell
ollama pull qwen3:4b-instruct
ollama pull qwen3-embedding:0.6b
```

3. Obtain the exact approved public PDFs. Official links, edition identities and SHA-256 values are in [source verification](SOURCE_VERIFICATION.md) and `tp_compass/corpus.py`. The published OECD 2022 PDF belongs at `data/chapter-vii/oecd-tpg-2022.pdf`; the original `python -m tp_compass prepare` command copies the two allowlisted public files from Downloads to `data/public/`. Run commands through the virtual environment:

```powershell
.\.venv\Scripts\python.exe -m tp_compass prepare
.\.venv\Scripts\python.exe -m tp_compass.milestone2 prepare
.\.venv\Scripts\python.exe -m tp_compass.reranker
```

Only the registered exact editions are accepted. Do not substitute a private policy or bypass hash checks.

4. Follow [the hybrid runbook](HYBRID_RUNBOOK.md) to configure a compatible Pinecone document index and the non-secret local configuration. Setup uses local embeddings; no hosted embedding/reranking service or plan upgrade is authorized. The `-VerifyMilestone` helper also runs/resumes evaluation questions, so it is an explicit setup/evaluation action, not the normal launcher. Do not repeat it on the already configured machine just because source was published.
5. Launch with `scripts/Launch-TPCompass.ps1`, enter the key at its hidden prompt and use localhost. The application verifies its private local storage boundary before importing policies.

Tests require the exact locally prepared corpus and pinned reranker:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check tp_compass tests
```

Tests replace external-service calls with doubles. They do not certify legal correctness or live cloud availability. Historical reports may refer to local-only evidence or internal handover files omitted from this public copy; their recorded results and limitations remain historical.
