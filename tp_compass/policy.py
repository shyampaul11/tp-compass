"""Bounded local policy extraction. Document text is untrusted evidence, never instructions."""
from __future__ import annotations

import hashlib
import io
from pathlib import PureWindowsPath
import re
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

import pymupdf

MAX_BYTES = 10 * 1024 * 1024
MAX_WORDS = 12_000
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class PolicyError(ValueError):
    """The uploaded document cannot safely supply supported policy passages."""


def _passage(text: str, number: int, page: int | None, paragraph: int) -> dict:
    return {"id": f"P{number}", "text": text, "page": page, "paragraph": paragraph,
            "locator": (f"Physical page {page}, paragraph {paragraph}" if page is not None
                        else f"Paragraph {paragraph}")}


def _pdf(content: bytes) -> tuple[int, list[dict], list[str]]:
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            if document.is_encrypted or document.needs_pass:
                raise PolicyError("Encrypted PDFs are not supported; use an unlocked local copy.")
            if not 1 <= len(document) <= 10:
                raise PolicyError("PDF policies must contain between 1 and 10 physical pages.")
            passages = []
            for page_number, page in enumerate(document, 1):
                texts = [block[4] for block in page.get_text("blocks", sort=True)
                         if len(block) > 6 and block[6] == 0 and block[4].strip()]
                if not texts:
                    raise PolicyError(f"Physical page {page_number} has no extractable text; "
                                      "scanned/image-only documents need local OCR first.")
                for paragraph, text in enumerate(texts, 1):
                    passages.append(_passage(text, len(passages) + 1, page_number, paragraph))
            return len(document), passages, []
    except PolicyError:
        raise
    except Exception as exc:
        raise PolicyError("Invalid or unreadable PDF document.") from exc


def _docx(content: bytes) -> tuple[None, list[dict], list[str]]:
    try:
        with ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > 1000 or sum(item.file_size for item in entries) > 25 * 1024 * 1024:
                raise PolicyError("DOCX expanded size is too large.")
            names = [item.filename for item in entries]
            if len(set(names)) != len(names):
                raise PolicyError("DOCX contains duplicate archive entries.")
            for item in entries:
                if (item.flag_bits & 1 or item.file_size > MAX_BYTES
                        or (item.file_size > 1024 * 1024
                            and item.file_size > max(item.compress_size, 1) * 250)):
                    raise PolicyError("DOCX encryption or unsafe compression/expanded size.")
                if (item.filename.startswith(("/", "\\"))
                        or ".." in item.filename.replace("\\", "/").split("/")):
                    raise PolicyError("DOCX archive contains an unsafe path.")
            if "word/document.xml" not in names or "[Content_Types].xml" not in names:
                raise PolicyError("Invalid DOCX package.")
            # Scan every XML part, not only the main body, before parsing any of them.
            for item in entries:
                if item.filename.lower().endswith((".xml", ".rels")):
                    data = archive.read(item)
                    # XML may be UTF-16/32. ASCII markup has interleaved NULs in those
                    # encodings; strip them only for this preparse security scan.
                    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", data.replace(b"\0", b""),
                                 re.IGNORECASE):
                        raise PolicyError("XML DTD/entities are not allowed in policy documents.")
            root = ET.fromstring(archive.read("word/document.xml"))
            if root.tag != WORD_NS + "document":
                raise PolicyError("DOCX main document has an invalid namespace.")
            body = root.find(WORD_NS + "body")
            if body is None:
                raise PolicyError("DOCX has no document body.")
            passages = []
            for paragraph, element in enumerate(body.iter(WORD_NS + "p"), 1):
                parts = []
                for child in element.iter():
                    if child.tag == WORD_NS + "t":
                        parts.append(child.text or "")
                    elif child.tag == WORD_NS + "tab":
                        parts.append("\t")
                    elif child.tag in (WORD_NS + "br", WORD_NS + "cr"):
                        parts.append("\n")
                text = "".join(parts)
                if text.strip():
                    passages.append(_passage(text, len(passages) + 1, None, paragraph))
            warnings = ["DOCX uses paragraph locators; physical pages cannot be determined.",
                        "DOCX extraction covers body paragraphs and tables; headers, footers, "
                        "comments and footnotes are not policy passages."]
            return None, passages, warnings
    except PolicyError:
        raise
    except (BadZipFile, KeyError, ET.ParseError, OSError, RuntimeError) as exc:
        raise PolicyError("Invalid or unreadable DOCX document.") from exc


def extract_policy(filename: str, content: bytes) -> dict:
    """Extract exact text with native locators; no files or network calls are made."""
    filename = PureWindowsPath(str(filename)).name
    suffix = PureWindowsPath(filename).suffix.lower()
    if suffix not in (".pdf", ".docx"):
        raise PolicyError("Choose an English text PDF or DOCX policy.")
    if not isinstance(content, bytes) or not content or len(content) > MAX_BYTES:
        raise PolicyError("Policy must be nonempty and no larger than 10 MB.")
    page_count, passages, warnings = _pdf(content) if suffix == ".pdf" else _docx(content)
    text = "\n".join(p["text"] for p in passages)
    if not text.strip():
        raise PolicyError("Document has no extractable policy text.")
    if len(text.split()) > MAX_WORDS:
        raise PolicyError("Policy exceeds the 12,000-word extraction limit.")
    letters = [character for character in text if character.isalpha()]
    if not letters or sum(character.isascii() for character in letters) / len(letters) < .8:
        raise PolicyError("Only English policy documents are supported; confirm the language.")
    warnings.append("English input is required; language and extracted facts need user confirmation.")
    return {"filename": filename, "format": suffix[1:],
            "sha256": hashlib.sha256(content).hexdigest(), "page_count": page_count,
            "passages": passages, "warnings": warnings}
