"""Text normalization for raw OCR output.

Cleans unicode artifacts, pipe characters, bullets, and excess whitespace
so downstream regex extractors operate on consistent text.
"""

from __future__ import annotations

import re
import unicodedata

_DASH_CHARS = "\u2013\u2014\u2212\u2015"
_QUOTE_CHARS = "\u2018\u2019\u201c\u201d"
_LEADING_DASH_RE = re.compile(r"^\s*[-–—]\s+")
_PAGE_BREAK_RE = re.compile(r"^-{2,}\s*PAGE BREAK\s*-{2,}$", re.I | re.M)
_TRAILING_PIPE_RE = re.compile(r"\s*\|\s*$")
_LEADING_PIPE_RE = re.compile(r"^\s*\|\s*")
_MULTI_SPACE_RE = re.compile(r"[^\S\n]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

# Whitelist: keep letters, digits, common punctuation, whitespace, and pipe.
# Everything else (© ® » etc.) is stripped.
_NON_WHITELISTED_RE = re.compile(r"[^a-zA-Z0-9\s.,;:!?/\-\"'@#$%&()+\[\]{}|~^`]")
_LEADING_JUNK_RE = re.compile(r"^\s*[:;>*(\[]+\s*")
_TRAILING_JUNK_AFTER_PERIOD_RE = re.compile(r"[.]\s*[:;>*(\[]+\s*$")
_LEADING_LETTER_PREFIX_RE = re.compile(r"^\s*[eiEI]\s+(?=[A-Z])")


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
        line = _NON_WHITELISTED_RE.sub("", line)
        line = _LEADING_JUNK_RE.sub("", line)
        line = _LEADING_LETTER_PREFIX_RE.sub("", line)
        line = _TRAILING_JUNK_AFTER_PERIOD_RE.sub(".", line)
        line = _LEADING_DASH_RE.sub("", line)
        line = _MULTI_SPACE_RE.sub(" ", line)
        lines.append(line.rstrip())
    text = "\n".join(lines)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()
