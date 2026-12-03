"""Shared stdlib helpers for OCR post-processing scripts."""

import os
import re
import unicodedata

HINH_RE = re.compile(r"^\[hinh-\d+-p\d+\]$")
PROTECTED_PREFIXES = ("@", "~", ">", "[poem]", "[/poem]", "[letter]", "[/letter]")


def read_text(path: str) -> str:
    """Read a UTF-8 file and normalize CRLF line endings to LF."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def list_page_files(directory: str, ext: str = "md") -> list[tuple[int, str]]:
    """Return sorted (page_num, path) tuples for page<N>.<ext> files in directory."""
    if not os.path.isdir(directory):
        return []
    pattern = re.compile(rf"^page(\d+)\.{re.escape(ext)}$")
    pages: list[tuple[int, str]] = []
    for name in os.listdir(directory):
        match = pattern.match(name)
        if match:
            pages.append((int(match.group(1)), os.path.join(directory, name)))
    pages.sort(key=lambda item: item[0])
    return pages


def clear_page_files(directory: str, ext: str = "md") -> None:
    """Remove stale page<N>.<ext> files in directory before regenerating outputs."""
    for _, path in list_page_files(directory, ext):
        os.remove(path)


def is_protected_line(line: str) -> bool:
    """Return True if line uses protected book syntax that must not be stripped as header/footer."""
    stripped = line.strip()
    if not stripped:
        return True
    if stripped == "###":
        return True
    if stripped.startswith(PROTECTED_PREFIXES):
        return True
    if HINH_RE.match(stripped):
        return True
    return False


def normalize_edge_line(line: str) -> str:
    """Normalize a candidate header/footer line for pattern matching only."""
    s = unicodedata.normalize("NFC", line.strip()).lower()
    s = re.sub(r"\d+", "#", s)
    return " ".join(s.split())
