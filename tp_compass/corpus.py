"""Hash-allowlisted public PDFs and paragraph/page-preserving extraction."""
from dataclasses import asdict, dataclass
from pathlib import Path
import hashlib
import json
import re

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "data" / "public"


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    version: str
    status: str
    authority: str
    jurisdiction: str
    url: str
    filename: str
    sha256: str
    pages: tuple[int, ...]
    units: tuple[str, ...]
    kind: str


SOURCES = (
    Source("nl-decree-2022", "Transfer Pricing Decree 2022 (English translation)",
           "2022-06-14-published-2022-07-01", "published_translation",
           "Netherlands administrative policy; unofficial English translation; Dutch original prevails",
           "NL", "https://www.government.nl/site/binaries/site-content/collections/documents/2022/07/01/international-tax-law-transfer-prices/international-tax-law-transfer-prices.pdf",
           "international-tax-law-transfer-prices.pdf",
           "9b897ea781de5830341bf911a3fa936b91bd020a7fa8a172d7fc277abc1e7425",
           (18, 19), ("6", "6.1", "6.2"), "dutch"),
    Source("oecd-ch7-draft-2026", "OECD Chapter VII public consultation document",
           "2026-06-01-consultation", "consultation_draft",
           "Proposed guidance only; not an adopted OECD position; do not rely on it as current guidance",
           "OECD-proposal", "https://www.oecd.org/content/dam/oecd/en/events/public-consultations/2026/6/public-consultation-on-taxation--revisions-to-chapter-vii-of-the-oecd-transfer-pricing-guidelines/public-consultation-document-special-considerations-intra-group-services.pdf",
           "public-consultation-document-special-considerations-intra-group-services.pdf",
           "9cf018e62e3cf820db3df8ea34d12fc8b8e445bf38ec4ffb62abd76df31b2ce2",
           (8, 9), ("7.13", "7.15", "7.16"), "oecd"),
)


@dataclass(frozen=True)
class Chunk:
    id: str
    source_id: str
    title: str
    version: str
    status: str
    authority: str
    jurisdiction: str
    url: str
    sha256: str
    paragraph: str
    pages: tuple[int, ...]
    part: int
    text: str

    def metadata(self):
        data = asdict(self)
        data["pages"] = [str(x) for x in self.pages]
        # Deliberately no local file path or user-supplied content.
        return data


def clean(text):
    return " ".join(text.split())


def extract_chunks(path: Path, source: Source) -> list[Chunk]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != source.sha256:
        raise ValueError("Public PDF hash mismatch; private or changed files cannot be ingested")
    lines = []
    with pymupdf.open(path) as doc:
        for number in source.pages:
            if number < 1 or number > len(doc):
                raise ValueError("Registered PDF page is missing")
            # Verified font sizes: Dutch body 9.96pt / footnotes 9pt;
            # OECD body 11.04pt / footnotes 9.96pt. These cutoffs are edition-specific.
            min_font = 9.5 if source.kind == "dutch" else 10.5
            page_lines = []
            for block in doc[number - 1].get_text("dict", sort=True)["blocks"]:
                for row in block.get("lines", []):
                    body = "".join(span["text"] for span in row["spans"]
                                   if span["size"] >= min_font)
                    page_lines.append(body)
            for line in page_lines:
                stripped = line.strip()
                if (not stripped or stripped.startswith(("CHAPTER VII OF", "© OECD",
                    "Auteursrecht", "Ministerie van Buitenlandse"))
                    or re.fullmatch(r"[\d\s|]+", stripped)):
                    continue
                lines.append((stripped, number))
    if source.kind == "oecd":
        pattern = re.compile(r"^(7\.\d+)\.\s*(.*)$")
    else:
        # Original section labels, not invented OECD paragraph numbers.
        pattern = re.compile(r"^(6(?:\.\d+)*)(?:\. | )(.+)$")
    units = []
    current = None
    for line, page in lines:
        match = pattern.match(line)
        if match:
            current = {"label": match[1], "lines": [], "pages": []}
            units.append(current)
            line = match[2]
        if current is not None:
            current["lines"].append(line)
            current["pages"].append(page)
    result = []
    for unit in units:
        if unit["label"] not in source.units:
            continue
        # Record the exact pages for each bounded part, including continued paragraphs.
        words = [(word, page) for line, page in zip(unit["lines"], unit["pages"])
                 for word in line.split()]
        for offset in range(0, len(words), 220):
            part_words = words[offset:offset + 220]
            text = " ".join(w for w, _ in part_words)
            pages = tuple(sorted({p for _, p in part_words}))
            part = offset // 220 + 1
            identity = f"{source.id}|{source.sha256}|{unit['label']}|{part}|{text}"
            cid = hashlib.sha256(identity.encode()).hexdigest()[:32]
            result.append(Chunk(cid, source.id, source.title, source.version, source.status,
                                source.authority, source.jurisdiction, source.url, source.sha256,
                                unit["label"], pages, part, text))
    missing = set(source.units) - {c.paragraph for c in result}
    if missing:
        raise ValueError(f"Expected native source units not found: {sorted(missing)}")
    return result


def load_chunks(folder=PUBLIC):
    return [c for source in SOURCES for c in extract_chunks(folder / source.filename, source)]


def prepare(downloads: Path, folder=PUBLIC):
    # Validate all inputs before creating/uploading any artifacts.
    chunks = [c for s in SOURCES for c in extract_chunks(downloads / s.filename, s)]
    folder.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        (folder / source.filename).write_bytes((downloads / source.filename).read_bytes())
    (folder / "sources.json").write_text(json.dumps([asdict(s) for s in SOURCES], indent=2),
                                        encoding="utf-8")
    (folder / "chunks.jsonl").write_text("\n".join(json.dumps(asdict(c)) for c in chunks),
                                        encoding="utf-8")
    return chunks


def namespace(digest: str):
    identity = "paragraph-v2-bodyfonts-220|qwen3-embedding:0.6b|1024|" + digest
    identity += "|".join(s.sha256 for s in SOURCES)
    return "tpcompass-m1-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
