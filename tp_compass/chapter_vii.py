"""Immutable Chapter VII editions; no arbitrary-file or policy ingestion interface."""
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
import re

import pymupdf

from .corpus import ROOT, SOURCES, Source, Chunk, clean

DATA = ROOT / "data" / "chapter-vii"
PUBLISHED_URL = "https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/01/oecd-transfer-pricing-guidelines-for-multinational-enterprises-and-tax-administrations-2022_57104b3a/0e655865-en.pdf"
PUBLISHED = Source(
    "oecd-ch7-published-2022", "OECD Transfer Pricing Guidelines 2022 — Chapter VII",
    "2022-01-20", "published_guidance", "Published OECD guidance, 2022 edition; not domestic legislation",
    "OECD", PUBLISHED_URL, "oecd-tpg-2022.pdf",
    "573d14f958bb9f5a097fade0ba663edb53b291987d69d03cb469f6c7dcf2ea06",
    tuple(range(315, 339)), tuple(f"7.{i}" for i in range(1, 66)), "oecd")
DRAFT = replace(SOURCES[1], pages=tuple(range(6, 47)),
                units=tuple(f"7.{i}" for i in range(1, 97)))
EDITIONS = (PUBLISHED, DRAFT)
ALGORITHM = "chapter-vii-v2-paragraph-220-no-overlap-exact-locators"


@dataclass(frozen=True)
class Passage(Chunk):
    heading: str
    units: tuple[str, ...]
    kind: str
    cross_references: tuple[str, ...]
    word_pages: tuple[int, ...]
    word_units: tuple[str, ...]

    def metadata(self):
        result = asdict(self)
        result.pop("word_pages")
        result.pop("word_units")
        for key in ("pages", "units", "cross_references"):
            result[key] = [str(x) for x in result[key]]
        return result


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def source_path(source):
    if source.id == PUBLISHED.id:
        return DATA / source.filename
    return ROOT / "data" / "public" / source.filename


def make_passages(source, unit, heading, kind, words, units=()):
    result = []
    for offset in range(0, len(words), 220):
        section = words[offset:offset + 220]
        text = " ".join(w[0] for w in section)
        pages = tuple(dict.fromkeys(w[1] for w in section))
        word_units = tuple(w[2] if len(w) > 2 else unit for w in section)
        identifiers = tuple(dict.fromkeys(([unit] if kind == "example" else []) + list(units or word_units)))
        identity = "|".join((ALGORITHM, source.id, source.sha256, kind, unit,
                             heading, str(offset), text, json.dumps(pages), json.dumps(identifiers)))
        result.append(Passage(
            hashlib.sha256(identity.encode()).hexdigest()[:32], source.id, source.title,
            source.version, source.status, source.authority, source.jurisdiction,
            source.url, source.sha256, unit, pages, offset // 220 + 1, text,
            heading, identifiers, kind,
            tuple(dict.fromkeys(re.findall(r"\b7\.\d+\b", text))),
            tuple(w[1] for w in section), word_units))
    return result


def extract(source):
    path = source_path(source)
    if not path.exists():
        raise ValueError("Approved source PDF missing; run the documented prepare command")
    if hashlib.sha256(path.read_bytes()).hexdigest() != source.sha256:
        raise ValueError("Approved source hash mismatch; no changed/private file will be ingested")
    result, auxiliary = [], []
    current, words, native = None, [], []
    heading, kind = "Chapter VII / A. Introduction", "guidance"
    current_heading = heading

    def flush():
        if current and words:
            result.extend(make_passages(source, current, current_heading, kind, words))

    with pymupdf.open(path) as doc:
        for number in source.pages:
            page = doc[number - 1]
            rows = sorted((row for b in page.get_text("dict")["blocks"]
                           for row in b.get("lines", [])), key=lambda r: (round(r["bbox"][1], 1), r["bbox"][0]))
            for row in rows:
                y = row["bbox"][1]
                # Verified edition-specific consultation boxes. Their nested quotation of
                # published 7.59 must not become draft 7.59 (which occurs on PDF page 20).
                question_box = source.id == DRAFT.id and (
                    (number == 12 and 366 <= y <= 567) or
                    (number == 18 and 229 <= y <= 473) or
                    (number == 20 and 140 <= y <= 345))
                text = clean("".join(s["text"] for s in row["spans"] if s["size"] >= 10.2))
                if question_box:
                    if text:
                        auxiliary.append({"kind": "consultation_question", "page": number, "text": text})
                    continue
                if not text or y < (75 if source.id == DRAFT.id else 55) or (source.id == DRAFT.id and y > 730):
                    # Keep footnote text in the extraction audit, separately from guidance.
                    small = clean("".join(s["text"] for s in row["spans"] if 9.5 <= s["size"] < 10.2))
                    if small and y > 500:
                        auxiliary.append({"kind": "footnote", "page": number, "text": small})
                    continue
                if text.startswith(("OECD TRANSFER", "CHAPTER VII OF", "© OECD", "Chapter VII")):
                    continue
                if re.fullmatch(r"[\d |]+", text):
                    continue
                if source.id == DRAFT.id and number >= 32:
                    example = re.match(r"^Example (\d+)\s*$", text)
                    if example:
                        flush()
                        current = f"Annex I / Example {example[1]}"
                        heading = current_heading = "Annex I to Chapter VII / " + text
                        words, native, kind = [], [current], "example"
                        continue
                    if text.startswith("Annex I to Chapter VII"):
                        flush()
                        current, words = None, []
                        continue
                    if current:
                        marker = re.match(r"^(\d+)\.\s*", text)
                        if marker:
                            native.append("Annex I paragraph " + marker[1])
                        words.extend((w, number, native[-1]) for w in text.split())
                    continue
                marker = re.match(r"^(7\.\d+)\.\s*(.*)$", text)
                # This sealed draft places the C.1.2 label/title inline between the
                # empty 7.45 marker and its prose. Separate the heading without
                # discarding that native paragraph or its first body sentence.
                if source.id == DRAFT.id and number == 17 and current == "7.45" and not words:
                    if text == "C.1.2.":
                        heading = current_heading = "C.1.2. Indirect-charge approaches"
                        continue
                    if text.startswith("Indirect-charge approaches Direct-charge"):
                        text = text.removeprefix("Indirect-charge approaches ")
                if marker:
                    flush()
                    current, words, native, kind = marker[1], [], [marker[1]], "guidance"
                    current_heading = heading
                    text = marker[2]
                elif (re.match(r"^[A-E]\.\d+(?:\.\d+)*\.?\s*", text) or
                      (re.match(r"^[A-E]\.\s+", text) and max(s["size"] for s in row["spans"]) >= 11.4)):
                    flush()
                    current, words, native = None, [], []
                    heading = text.replace("\x07", "")
                    continue
                elif max(s["size"] for s in row["spans"]) >= 11.4 and current is None:
                    heading = clean(heading + " " + text)
                    continue
                if current:
                    words.extend((w, number) for w in text.split())
        flush()
        if source.id == DRAFT.id:
            status = clean(doc[2].get_text().split("Status of the Discussion Draft", 1)[1])
            result.extend(make_passages(source, "Status of the Discussion Draft",
                          "Status of the Discussion Draft", "status_notice",
                          [(w, 3) for w in status.split()]))
    actual = {u for c in result for u in c.units if u.startswith("7.")}
    if actual != set(source.units):
        raise ValueError("Native Chapter VII paragraph coverage incomplete: " + source.id + " missing " + str(sorted(set(source.units) - actual)) + "; extraction stopped")
    return result, auxiliary


def load_chunks():
    return [c for source in EDITIONS for c in extract(source)[0]]


def controlled_subset(chunks):
    units = {PUBLISHED.id: {"7.6", "7.9", "7.11", "7.12", "7.13", "7.20", "7.45", "7.61"},
             DRAFT.id: {"7.13", "7.15", "7.24", "7.32", "7.35", "7.52", "7.76", "7.92"}}
    return [c for c in chunks if c.paragraph in units.get(c.source_id, set())]


def fixed_chunks(subset):
    result = []
    for source in EDITIONS:
        original = [c for c in subset if c.source_id == source.id]
        # Preserve the exact source location of every included word.
        words = []
        for c in original:
            words.extend((w, p, u, c) for w, p, u in zip(c.text.split(), c.word_pages, c.word_units))
        for start in range(0, len(words), 220):
            section = words[start:start + 220]
            touched = list({c.id: c for _, _, _, c in section}.values())
            heading = " / ".join(dict.fromkeys(c.heading for c in touched))
            base = make_passages(source, f"Fixed block {start // 220 + 1}", heading,
                                 "fixed_baseline", [(w, p, u) for w, p, u, _ in section])[0]
            result.append(base)
    return result


def namespace(chunks, digest, strategy):
    fingerprint = json.dumps([ALGORITHM, digest, "1024", strategy, [c.id for c in chunks]])
    return "tpcompass-m2-" + strategy + "-" + hashlib.sha256(fingerprint.encode()).hexdigest()[:16]


def prepare():
    chunks = load_chunks()
    atomic_json(DATA / "sources.json", [asdict(s) for s in EDITIONS])
    atomic_json(DATA / "chunks.json", [asdict(c) for c in chunks])
    atomic_json(DATA / "extraction-audit.json", {s.id: extract(s)[1] for s in EDITIONS})
    return chunks
