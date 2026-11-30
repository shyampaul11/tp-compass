"""Pinned 23 MB AVX2 cross-encoder; only local ONNX inference at question time."""
import hashlib
import json
from pathlib import Path

import httpx

from .chapter_vii import ROOT, atomic_json

MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
ONNX_SHA = "c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9"
FOLDER = ROOT / "data" / "hybrid" / "reranker"
FILES = ("onnx/model_quint8_avx2.onnx", "tokenizer.json", "tokenizer_config.json", "config.json", "README.md")
FILE_HASHES = {
    "model_quint8_avx2.onnx": ONNX_SHA,
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "tokenizer_config.json": "a5c2e5a7b1a29a0702cd28c08a399b5ecc110c263009d17f7e3b415f25905fd8",
    "config.json": "380e02c93f431831be65d99a4e7e5f67c133985bf2e77d9d4eba46847190bacc",
    "README.md": "7c0ec39941d0d1d766ccde671f592971d82fe45b7eea550a80d1ea864ebc3baa"}
SETTINGS = {"model": MODEL, "revision": REVISION, "license": "Apache-2.0", "provider": "CPUExecutionProvider",
            "artifact": "model_quint8_avx2.onnx", "sha256": ONNX_SHA,
            "candidate_limit": 24, "batch_size": 4, "max_pair_tokens": 512,
            "intra_op_threads": 4, "inter_op_threads": 1}


def setup():
    FOLDER.mkdir(parents=True, exist_ok=True)
    manifest = {"settings": SETTINGS, "files": {}}
    with httpx.Client(timeout=120, trust_env=False, follow_redirects=True) as client:
        for name in FILES:
            target = FOLDER / Path(name).name
            if not target.exists():
                url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
                try:
                    response = client.get(url)
                    response.raise_for_status()
                except httpx.HTTPError:
                    raise ValueError("Pinned public reranker download failed; no provider fallback") from None
                temp = target.with_suffix(target.suffix + ".tmp")
                temp.write_bytes(response.content)
                temp.replace(target)
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            if digest != FILE_HASHES[target.name]:
                raise ValueError("Pinned reranker artifact hash mismatch; refusing to reseal or load")
            manifest["files"][target.name] = digest
    atomic_json(FOLDER / "manifest.json", manifest)
    return manifest


class LocalReranker:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        try:
            manifest = json.loads((FOLDER / "manifest.json").read_text(encoding="utf-8"))
            if manifest["settings"] != SETTINGS or manifest.get("files") != FILE_HASHES:
                raise ValueError("Reranker manifest settings mismatch")
            for name, digest in manifest["files"].items():
                if hashlib.sha256((FOLDER / name).read_bytes()).hexdigest() != digest:
                    raise ValueError("Reranker artifact checksum mismatch")
            if manifest["files"].get("model_quint8_avx2.onnx") != ONNX_SHA:
                raise ValueError("Reranker model revision mismatch")
        except (OSError, KeyError, json.JSONDecodeError):
            raise ValueError("Local reranker is not prepared; run python -m tp_compass.reranker") from None
        self.tokenizer = Tokenizer.from_file(str(FOLDER / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512, strategy="longest_first")
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads, options.inter_op_num_threads = 4, 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        self.session = ort.InferenceSession(str(FOLDER / "model_quint8_avx2.onnx"),
            sess_options=options, providers=["CPUExecutionProvider"])

    def rank(self, question, chunks):
        import numpy as np
        if len(chunks) > 24:
            raise ValueError("Local reranker candidate bound exceeded")
        scores = {}
        for start in range(0, len(chunks), 4):
            batch = chunks[start:start+4]
            encoded = self.tokenizer.encode_batch([(question[:2000], c.heading + " " + c.paragraph + " " + c.text) for c in batch])
            inputs = {"input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
                "attention_mask": np.array([e.attention_mask for e in encoded], dtype=np.int64),
                "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64)}
            inputs = {k: v for k, v in inputs.items() if k in {i.name for i in self.session.get_inputs()}}
            values = self.session.run(None, inputs)[0].reshape(-1)
            if len(values) != len(batch) or not np.isfinite(values).all():
                raise ValueError("Invalid local cross-encoder output")
            scores.update({c.id: float(value) for c, value in zip(batch, values)})
        return sorted(chunks, key=lambda c: (-scores[c.id], c.id)), scores


if __name__ == "__main__":
    setup()
    print("Pinned local CPU reranker prepared; no inference service or paid model enabled")
