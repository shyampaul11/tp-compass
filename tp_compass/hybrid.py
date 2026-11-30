"""One fixed hybrid pipeline: managed BM25 + local dense, RRF, local rerank."""
import math
import re
import time

import httpx

from . import services
from .chapter_vii import EDITIONS, DRAFT as DRAFT

INDEX = "tp-compass-hybrid"
API_VERSION = "2026-07"
BRANCH_LIMIT, CANDIDATE_LIMIT, FINAL_LIMIT, REFERENCE_LIMIT, RRF_K = 12, 24, 4, 2, 60
SCHEMA = {"fields": {
    "body": {"type": "string", "full_text_search": {"language": "en", "stemming": True, "stop_words": True}},
    "embedding": {"type": "dense_vector", "dimension": 1024, "metric": "cosine"}}}
CREATE = {"name": INDEX, "deployment": {"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"},
          "schema": SCHEMA, "read_capacity": {"mode": "OnDemand"}}


def validate_document_index(data):
    fields = data.get("schema", {}).get("fields", {})
    dense = fields.get("embedding", {})
    body = fields.get("body", {})
    if (data.get("name") != INDEX or set(fields) != {"embedding", "body"}
        or dense.get("type") != "dense_vector" or dense.get("dimension") != 1024
        or dense.get("metric") != "cosine" or body.get("type") != "string"
        or "full_text_search" not in body
        or any(k in repr(data.get("schema", {})) for k in ("'embed':", "'sparse_embed':"))
        or data.get("embed") or data.get("read_capacity", {}).get("mode") != "OnDemand"):
        raise ValueError("Existing hybrid index is incompatible; preserved without reconfiguration")
    if any(data.get("deployment", {}).get(k) != v for k, v in CREATE["deployment"].items()):
        raise ValueError("Existing hybrid deployment differs from managed AWS us-east-1; preserved")
    analyzer = body["full_text_search"]
    if analyzer != SCHEMA["fields"]["body"]["full_text_search"]:
        raise ValueError("Hybrid BM25 analyzer differs from the fixed English configuration")
    checked = services.Pinecone("host-validation", data.get("host", ""), "validation")
    checked.client.close()
    return data


def ensure_index(key, transport=None, sleep=time.sleep):
    if not key:
        raise ValueError("Enter the key at the hidden local terminal prompt")
    with httpx.Client(base_url="https://api.pinecone.io", timeout=30, trust_env=False,
                      follow_redirects=False, transport=transport,
                      headers={"Api-Key": key, "X-Pinecone-Api-Version": API_VERSION}) as client:
        response = client.get("/indexes/" + INDEX)
        created = False
        if response.status_code == 404:
            response = client.post("/indexes", json=CREATE)
            if response.status_code == 409:
                response = client.get("/indexes/" + INDEX)
            else:
                created = response.is_success
        if not response.is_success:
            raise ValueError(f"Hybrid index unavailable within existing plan/permissions (HTTP {response.status_code}); no upgrade or paid alternative attempted")
        data = validate_document_index(response.json())
        for _ in range(30):
            if data.get("status", {}).get("ready"):
                return data, created
            sleep(2)
            response = client.get("/indexes/" + INDEX)
            if not response.is_success:
                raise ValueError("Hybrid index readiness check failed; existing data preserved")
            data = validate_document_index(response.json())
        raise ValueError("Hybrid index not ready yet; rerun safely to reuse it")


class Documents(services.Pinecone):
    def __init__(self, key, host, namespace, chunks, transport=None):
        super().__init__(key, host, namespace, transport, allowed_chunks=chunks)
        self.client.headers["X-Pinecone-Api-Version"] = API_VERSION
        self.prefix = f"/namespaces/{namespace}/documents"

    def filter(self, scope):
        statuses = {"published": ["published_guidance"], "draft": ["consultation_draft"],
                    "both": ["published_guidance", "consultation_draft"]}[scope]
        return {"$and": [{"status": {"$in": statuses}}, {"$or": [
            {"source_id": {"$eq": s.id}, "version": {"$eq": s.version}, "sha256": {"$eq": s.sha256}}
            for s in EDITIONS if s.status in statuses]}]}

    def search(self, scoring, scope):
        data = self._post(self.prefix + "/search", {"top_k": BRANCH_LIMIT,
            "score_by": [scoring], "filter": self.filter(scope), "include_fields": ["source_id", "version", "status", "sha256"]})
        if data.get("namespace") != self.namespace or not isinstance(data.get("matches"), list):
            raise ValueError("Invalid document search response")
        statuses = {"published": {"published_guidance"}, "draft": {"consultation_draft"},
                    "both": {"published_guidance", "consultation_draft"}}[scope]
        # Only IDs are used; remote passage text and generated metadata are never evidence.
        return list(dict.fromkeys(m["_id"] for m in data["matches"][:BRANCH_LIMIT]
            if m.get("_id") in self.allowed and self.allowed[m["_id"]].status in statuses))

    def fetch(self, ids):
        data = self._post(self.prefix + "/fetch", {"ids": ids, "include_fields": ["*"]})
        records = data.get("documents")
        if data.get("namespace") != self.namespace or not isinstance(records, dict) or any(
            cid not in ids or not isinstance(doc, dict) or doc.get("_id") != cid for cid, doc in records.items()):
            raise ValueError("Invalid document fetch response/namespace; no upload is permitted")
        return records

    @staticmethod
    def document(chunk, vector):
        return chunk.metadata() | {"_id": chunk.id, "body": chunk.heading + "\n" + chunk.paragraph + "\n" + chunk.text,
                                  "embedding": services.vector_checked(vector)}

    def upsert(self, chunks, vectors):
        if not chunks or len(chunks) != len(vectors) or any(self.allowed.get(c.id) != c for c in chunks):
            raise ValueError("Only verified public chunks and aligned local vectors can be uploaded")
        result = self._post(self.prefix + "/upsert", {"documents": [self.document(c, v) for c, v in zip(chunks, vectors)]})
        if result.get("upserted_count") != len(chunks) or result.get("errors"):
            raise ValueError("Document upsert incomplete; rerun safely to resume missing IDs")
        return len(chunks)

    def verify(self, records, chunks, vectors):
        for chunk, vector in zip(chunks, vectors):
            if chunk.id not in records:
                continue
            actual = records[chunk.id].copy()
            values = actual.pop("embedding", [])
            expected = self.document(chunk, vector)
            expected.pop("embedding")
            if (actual != expected or len(values) != 1024 or any(
                type(a) not in (int, float) or not math.isclose(a, b, rel_tol=1e-5, abs_tol=1e-6)
                for a, b in zip(values, vector))):
                raise ValueError("Existing document conflict; stopped without replacing data")


def rrf(dense, keyword):
    scores = {}
    for result in (dense, keyword):
        for rank, cid in enumerate(dict.fromkeys(result), 1):
            scores[cid] = scores.get(cid, 0) + 1 / (RRF_K + rank)
    ids = sorted(scores, key=lambda cid: (-scores[cid], cid))
    return ids[:CANDIDATE_LIMIT], scores


def explicit_chunks(question, chunks, scope):
    statuses = {"published": {"published_guidance"}, "draft": {"consultation_draft"},
                "both": {"published_guidance", "consultation_draft"}}[scope]
    units = set(re.findall(r"\b7\.\d+\b", question))
    examples = set(re.findall(r"\bExample\s+(\d+)\b", question, re.I))
    return [c for c in chunks if c.status in statuses and (c.paragraph in units or
            any(c.paragraph == "Annex I / Example " + n for n in examples))]


def final_evidence(question, ranked, chunks, scope):
    from .coverage import primary_passages
    permitted = {"published": {"published_guidance"}, "draft": {"consultation_draft"},
                 "both": {"published_guidance", "consultation_draft"}}[scope]
    trusted = {c.id: c for c in chunks if c.status in permitted}
    ranked = [c for c in ranked if trusted.get(c.id) == c]
    required = list({c.id: c for c in explicit_chunks(question, chunks, scope) + primary_passages(question, chunks, scope)}.values())
    # Explicitly requested evidence is essential; reserve bounded slots before
    # incidental cross-references rather than losing an annex behind an earlier hit.
    chosen = list({c.id: c for c in required}.values())[:6]
    if scope == "both":
        for status in ("published_guidance", "consultation_draft"):
            best = next((c for c in ranked if c.status == status), None)
            if best and best not in chosen and len(chosen) < FINAL_LIMIT:
                chosen.append(best)
    for c in ranked[:FINAL_LIMIT]:
        if c not in chosen and len(chosen) < FINAL_LIMIT:
            chosen.append(c)
    references = []
    for origin in chosen[:FINAL_LIMIT]:
        examples = re.findall(r"Example\s+(\d+)", origin.text)
        references.extend(c for c in chunks if c.source_id == origin.source_id and c not in chosen and (
            c.paragraph in origin.cross_references or any(c.paragraph == "Annex I / Example " + n for n in examples)))
    for c in references:
        if c not in chosen and len(chosen) < FINAL_LIMIT + REFERENCE_LIMIT:
            chosen.append(c)
    requested_units = set(re.findall(r"\b7\.\d+\b", question)) | {
        "Annex I / Example " + n for n in re.findall(r"\bExample\s+(\d+)\b", question, re.I)}
    covered_units = {c.paragraph for c in chosen}
    missing = any(c not in chosen for c in required) or not requested_units.issubset(covered_units)
    comparative = (re.search(r"compar|difference|versus|\bvs\b", question, re.I)
                   and re.search(r"published|2022", question, re.I)
                   and re.search(r"draft|proposed|consultation|2026", question, re.I))
    if scope == "both" and comparative and {c.status for c in chosen} != permitted:
        missing = True
    return chosen, missing


class Retrieval:
    def __init__(self, research, docs, reranker):
        self.research, self.docs, self.reranker = research, docs, reranker

    def retrieve(self, question, scope):
        from .milestone2 import public_query
        query = public_query(question)
        if not query and explicit_chunks(question, self.research.chunks, scope):
            query = "OECD Chapter VII intra-group services guidance"
        if not query:
            return [], {"reason": "No supported public research topic; no external query sent"}
        if re.search(r"(?:full text|complete text).*Chapter\s+(?:I|II|III|V|VI|VIII)\b", question, re.I):
            return [], {"reason": "Requested chapter is outside the active approved corpus"}
        start = time.perf_counter()
        vector = self.research.ollama.embed(query)
        dense = self.docs.search({"type": "dense_vector", "fields": ["embedding"], "values": vector}, scope)
        keyword = self.docs.search({"type": "text", "fields": ["body"], "query": query}, scope)
        fused, scores = rrf(dense, keyword)
        candidates = [self.docs.allowed[cid] for cid in fused]
        # Required public locators are resolved locally; original input never becomes
        # a keyword query or query embedding sent to Pinecone.
        required = explicit_chunks(question, self.research.chunks, scope)
        candidates = list({c.id: c for c in required + candidates}.values())[:CANDIDATE_LIMIT]
        ranked, rerank_scores = self.reranker.rank(question, candidates)
        evidence, missing = final_evidence(question, ranked, self.research.chunks, scope)
        details = {"pipeline": "dense+pinecone-bm25+rrf+local-cross-encoder", "namespace": self.docs.namespace,
            "public_query": query, "dense_ids": dense, "bm25_ids": keyword, "rrf_ids": fused,
            "rrf_scores": scores, "reranked_ids": [c.id for c in ranked], "rerank_scores": rerank_scores,
            "retrieved_ids": [c.id for c in evidence], "retrieval_seconds": round(time.perf_counter()-start, 3)}
        if missing:
            return [], details | {"reason": "Required supporting provisions or authority coverage are missing from the bounded evidence; insufficient evidence"}
        return evidence, details
