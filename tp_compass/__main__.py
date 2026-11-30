"""Small public-question CLI; no policy upload or free-text cloud query surface."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

from . import corpus, services, workflow

QUESTIONS = {
    "benefit-test": ("What makes an activity an intra-group service under the Dutch 2022 decree?",
                     "published_translation"),
    "draft-benefit-test": ("How does paragraph 7.13 of the OECD 2026 consultation draft define the benefit test?",
                           "consultation_draft"),
    "shareholder": ("What does the Dutch 2022 decree say about charging shareholder activities?",
                    "published_translation"),
    "unanswerable": ("What exact worldwide hourly rate must every group charge for payroll services?",
                     "published_translation"),
}


def verified_matches(matches, chunks, status):
    local = {c.id: c for c in chunks if c.status == status}
    found = []
    for match in matches[:4]:
        cid = match.get("id")
        if cid in local and local[cid] not in found:
            found.append(local[cid])
    return found


def embedding_cache(chunks, ollama):
    digest = ollama.models()["qwen3-embedding:0.6b"]
    namespace = corpus.namespace(digest)
    cache = corpus.PUBLIC / "embeddings.json"
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        if data.get("namespace") == namespace and data.get("ids") == [c.id for c in chunks]:
            vectors = [services.vector_checked(v) for v in data["vectors"]]
            if len(vectors) != len(chunks):
                raise ValueError("Public embedding cache count mismatch")
            return namespace, vectors
    vectors = []
    for i, chunk in enumerate(chunks, 1):
        print(f"Embedding verified public chunk {i}/{len(chunks)}", flush=True)
        vectors.append(ollama.embed(chunk.text))
    cache.write_text(json.dumps({"namespace": namespace, "embedding_digest": digest,
        "ids": [c.id for c in chunks], "vectors": vectors}), encoding="utf-8")
    return namespace, vectors


def connection(namespace, chunks):
    return services.Pinecone(os.getenv("PINECONE_API_KEY", ""),
        os.getenv("PINECONE_INDEX_HOST", ""), namespace, allowed_chunks=chunks)


def display(result):
    print(f"\nStatus: {result['status']}")
    print(result["reason"])
    for claim, citation in zip(result["claims"], result["citations"]):
        print(f"\n[{citation['label']}] {claim['quote']}")
        unit = "Section" if citation["source_id"] == "nl-decree-2022" else "Paragraph"
        print(f"  {citation['title']} | {unit} {citation['paragraph']} | part {citation['part']}")
        print(f"  Physical PDF page(s): {', '.join(str(p) for p in citation['pages'])}")
        print(f"  Version: {citation['version']} | jurisdiction: {citation['jurisdiction']}")
        print(f"  Authority: {citation['authority']}")
        print(f"  PDF SHA-256: {citation['sha256']}")
        print(f"  Original: {citation['url']}#page={citation['pages'][0]}")
    print("\nResearch aid only. Citation provenance is checked; human interpretation/relevance review is required.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="TP Compass public-source RAG milestone")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Local models and configuration presence; no paid calls")
    prep = sub.add_parser("prepare", help="Verify and extract only the two approved public PDFs")
    prep.add_argument("--downloads", type=Path, default=Path.home() / "Downloads")
    sub.add_parser("embed", help="Generate/cache local Qwen embeddings; no external requests")
    sub.add_parser("ingest", help="Upload verified public vectors into configured Pinecone index")
    sub.add_parser("catalog", help="List permitted generic public research questions")
    ask = sub.add_parser("ask", help="Retrieve from Pinecone and answer locally with exact citations")
    ask.add_argument("question_id", choices=QUESTIONS)
    ask.add_argument("--json", action="store_true")
    sub.add_parser("local-check", help="Local component integration only; NOT a Pinecone retrieval")
    args = parser.parse_args(argv)
    try:
        if args.command == "catalog":
            for key, (question, scope) in QUESTIONS.items():
                print(f"{key}: {question} [{scope}]")
            return 0
        if args.command == "prepare":
            chunks = corpus.prepare(args.downloads)
            print(f"Prepared {len(chunks)} hash-verified public chunks. No network/model call.")
            for chunk in chunks:
                print(f"  {chunk.source_id} {chunk.paragraph} part {chunk.part}: PDF pages {chunk.pages}")
            return 0
        ollama = services.Ollama()
        if args.command == "doctor":
            report = {"python": sys.version.split()[0], "models": ollama.models(),
                      "pinecone_api_key_present": bool(os.getenv("PINECONE_API_KEY")),
                      "pinecone_index_host_present": bool(os.getenv("PINECONE_INDEX_HOST")),
                      "langsmith_tracing": "disabled", "openai_calls": "not implemented",
                      "public_sources_prepared": all((corpus.PUBLIC / s.filename).exists()
                                                     for s in corpus.SOURCES)}
            print(json.dumps(report, indent=2))
            return 0
        chunks = corpus.load_chunks()  # Re-extract from sealed PDFs; never trust editable JSONL text.
        if args.command == "embed":
            ns, vectors = embedding_cache(chunks, ollama)
            print(f"Cached {len(vectors)} local 1024-dimensional vectors. Namespace: {ns}")
            return 0
        models = ollama.models()
        ns = corpus.namespace(models["qwen3-embedding:0.6b"])
        if args.command == "ingest":
            pc = connection(ns, chunks)  # Missing credentials stop before any cloud upload.
            pc.check_dimension()
            _, vectors = embedding_cache(chunks, ollama)
            count = pc.upsert(chunks, vectors)
            print(f"Pinecone confirmed {count} public vectors in {ns}.")
            print("Pinecone is eventually consistent; wait briefly before asking.")
            return 0
        start = time.perf_counter()
        if args.command == "local-check":
            print("LOCAL COMPONENT CHECK: fixed verified passage, no Pinecone retrieval or upload.")
            question = QUESTIONS["draft-benefit-test"][0]
            vector = ollama.embed(question)
            print(f"Local query embedding dimensions: {len(vector)}")
            selected = [c for c in chunks if c.source_id == "oecd-ch7-draft-2026"
                        and c.paragraph == "7.13"]
            result = workflow.run(question, lambda _: selected, ollama.generate)
        else:
            question, status = QUESTIONS[args.question_id]
            pc = connection(ns, chunks)
            pc.check_dimension()
            def retrieve(q):
                return verified_matches(pc.query(ollama.embed(q), status), chunks, status)
            result = workflow.run(question, retrieve, ollama.generate)
        result["elapsed_seconds"] = round(time.perf_counter() - start, 2)
        if getattr(args, "json", False):
            print(json.dumps({k: result[k] for k in
                  ("status", "claims", "citations", "reason", "elapsed_seconds")}, indent=2))
        else:
            display(result)
            print(f"Observed active processing: {result['elapsed_seconds']} seconds")
        return 0 if result["status"] == "supported" else 2
    except FileNotFoundError:
        print("Required public PDFs are missing. Run prepare with the approved files in Downloads.",
              file=sys.stderr)
        return 1
    except (ValueError, KeyError, TypeError, OSError):
        # Print only known safe errors, not HTTP request objects, API keys or raw response bodies.
        exc = sys.exception()
        message = str(exc) if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError) else "Invalid configuration or local data; run doctor and prepare again."
        print(f"TP Compass: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
