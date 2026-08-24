"""Text normalization for raw OCR output.

Cleans unicode artifacts, pipe characters, bullets, and excess whitespace
so downstream regex extractors operate on consistent text.
"""

from __future__ import annotations

import re
import unicodedata

_DASH_CHARS = "\u2013\u2014\u2212\u2015"
_QUOTE_CHARS = "\u2018\u2019\u201c\u201d"
_BULLET_RE = re.compile(r"^\s*[•▸➤✓✔◦∘]\s*")
_LEADING_DASH_RE = re.compile(r"^\s*[-–—]\s+")
_PAGE_BREAK_RE = re.compile(r"^-{2,}\s*PAGE BREAK\s*-{2,}$", re.I | re.M)
_TRAILING_PIPE_RE = re.compile(r"\s*\|\s*$")
_LEADING_PIPE_RE = re.compile(r"^\s*\|\s*")
_MULTI_SPACE_RE = re.compile(r"[^\S\n]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean(raw_text: str) -> str:
    """Normalize raw OCR text for extraction."""
    text = unicodedata.normalize("NFKC", raw_text)
    text = text.replace("\u00a0", " ")
    for ch in _DASH_CHARS:
        text = text.replace(ch, "-")
    for ch in _QUOTE_CHARS:
        text = text.replace(ch, "'")
    lines = []
    for line in text.splitlines():
        if _PAGE_BREAK_RE.match(line.strip()):
            continue
        line = _LEADING_PIPE_RE.sub("", line)
        line = _TRAILING_PIPE_RE.sub("", line)
        line = _BULLET_RE.sub("", line)
        line = _LEADING_DASH_RE.sub("", line)
        line = _MULTI_SPACE_RE.sub(" ", line)
        lines.append(line.rstrip())
    text = "\n".join(lines)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()
