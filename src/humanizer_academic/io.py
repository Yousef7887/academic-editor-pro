"""Read manuscripts. TXT and Markdown always; DOCX with the standard library; PDF only if pypdf is installed.

DOCX: paragraphs are read from word/document.xml; table rows become '| a | b |' lines so the table
exclusion works; footnotes, comments, text boxes and tracked-change metadata are NOT read.
PDF: text extraction from PDF is lossy (reading order, ligatures, right-to-left Arabic may come out
reversed). Results from PDF input are marked as unverified extraction.
"""
from __future__ import annotations

import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML_BYTES = 60 * 1024 * 1024  # refuse suspiciously large (zip-bomb) document parts


@dataclass
class Document:
    text: str
    name: str
    fmt: str
    warnings: list[str] = field(default_factory=list)


def _para_text(p) -> str:
    parts = []
    for node in p.iter():
        if node.tag == W + "t" and node.text:
            parts.append(node.text)
        elif node.tag == W + "tab":
            parts.append("\t")
        elif node.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts)


def read_docx(path: Path) -> Document:
    warnings = ["DOCX: footnotes, endnotes, comments, headers/footers and text boxes are not read."]
    with zipfile.ZipFile(path) as z:
        info = z.getinfo("word/document.xml")
        if info.file_size > MAX_XML_BYTES:
            raise ValueError("word/document.xml is unusually large; refusing to parse.")
        root = ET.fromstring(z.read(info))
    body = root.find(W + "body")
    lines: list[str] = []
    for child in body if body is not None else []:
        if child.tag == W + "p":
            style = child.find(f"{W}pPr/{W}pStyle")
            txt = _para_text(child)
            if style is not None and str(style.get(W + "val", "")).lower().startswith(("heading", "title")) and txt.strip():
                level = "".join(ch for ch in style.get(W + "val", "") if ch.isdigit()) or "1"
                txt = "#" * min(6, int(level)) + " " + txt
            lines.append(txt)
        elif child.tag == W + "tbl":
            for row in child.iter(W + "tr"):
                cells = [" ".join(_para_text(p) for p in tc.iter(W + "p")).strip() for tc in row.iter(W + "tc")]
                lines.append("| " + " | ".join(cells) + " |")
            lines.append("")
    if root.find(f".//{W}ins") is not None or root.find(f".//{W}del") is not None:
        warnings.append("DOCX contains tracked changes; inserted and deleted runs were both read as text.")
    return Document("\n".join(lines), path.name, "docx", warnings)


def read_pdf(path: Path) -> Document:
    try:
        from pypdf import PdfReader  # optional dependency
    except ImportError as e:
        raise RuntimeError("PDF input needs the optional 'pypdf' package: pip install pypdf") from e
    reader = PdfReader(str(path))
    pages = [(p.extract_text() or "") for p in reader.pages]
    text = "\n\n".join(pages)
    warnings = [
        "PDF: text extraction is approximate. Reading order, hyphenation, ligatures and right-to-left Arabic "
        "may be wrong; verify findings against the source document. Extraction completeness is NOT guaranteed.",
    ]
    empty = sum(1 for p in pages if not p.strip())
    if empty:
        warnings.append(f"PDF: {empty} page(s) produced no text (scanned images need OCR, which is not included).")
    return Document(text, path.name, "pdf", warnings)


def read(path: str | Path) -> Document:
    if str(path) == "-":
        import sys
        return Document(sys.stdin.read(), "<stdin>", "txt")
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".docx":
        return read_docx(p)
    if suffix == ".pdf":
        return read_pdf(p)
    if suffix in (".doc", ".odt", ".rtf", ".pages"):
        raise ValueError(f"Unsupported format {suffix}; save as .docx, .md or .txt.")
    return Document(p.read_text(encoding="utf-8-sig"), p.name, "md" if suffix in (".md", ".markdown") else "txt")
