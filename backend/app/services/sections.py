"""Section detection and structured text extraction.

Detects document sections by heading vocabulary and captures bulleted
or enumerated content under each section.
"""

from __future__ import annotations

import re

_SENTENCE_END_RE = re.compile(r"[.!?]\s*$")

_SECTION_HEADINGS = {
    "observations": "observations",
    "findings": "findings",
    "impression": "impression",
    "impressions": "impression",
    "advice": "advice",
    "adv": "advice",
    "recommendation": "advice",
    "recommendations": "advice",
    "disclaimer": "disclaimer",
}

_HEADING_WORD_RE = re.compile(
    r"^(?:[•\-*>]\s*)?(?:"
    + "|".join(re.escape(h) for h in _SECTION_HEADINGS)
    + r")(?=[^a-zA-Z]|$)",
    re.I | re.M,
)

_COLON_SPLIT_RE = re.compile(r"[:|\-]\s*(.+)")

_BULLET_RE = re.compile(
    r"^\s*(?:[-*]\s+|(?:\d+[\.\)]\s+))?(.+)"
)


def _join_continuation_lines(items: list[str]) -> list[str]:
    """Conservatively merge continuation lines into previous items.

    A line is a continuation if the previous item doesn't end with sentence-
    ending punctuation (.!?) and the line is not a section heading.
    """
    if len(items) <= 1:
        return items
    merged = [items[0]]
    for item in items[1:]:
        prev = merged[-1]
        is_continuation = (
            not _SENTENCE_END_RE.search(prev)
            and not _HEADING_WORD_RE.match(item)
        )
        if is_continuation:
            merged[-1] = prev + " " + item
        else:
            merged.append(item)
    return merged


def detect_headings(text: str) -> list[tuple[str, int, int]]:
    """Return list of (canonical_name, content_start, heading_line_start).

    heading_line_start is where the heading line begins (to bound the
    previous section's content). content_start is where actual content
    begins (after colon/dash separator if present).
    """
    results = []
    for m in _HEADING_WORD_RE.finditer(text):
        raw_word = m.group(0).strip().rstrip(":").rstrip("-").strip().lower()
        canonical = _SECTION_HEADINGS.get(raw_word, raw_word)
        line_start = text.rfind("\n", 0, m.start()) + 1
        line_end = text.find("\n", m.end())
        if line_end == -1:
            line_end = len(text)
        after_heading = text[m.end():line_end]
        colon_m = _COLON_SPLIT_RE.match(after_heading)
        if colon_m and colon_m.group(1).strip():
            content_start = m.end() + after_heading.index(colon_m.group(1))
        else:
            content_start = line_end + 1 if line_end < len(text) else line_end
        results.append((canonical, content_start, line_start))
    return results


def extract_sections(text: str) -> dict[str, list[str]]:
    """Extract structured sections from text.

    Returns dict mapping canonical section name to list of captured lines.
    Only captures content under known clinical headings.
    """
    headings = detect_headings(text)
    if not headings:
        return {}

    sections: dict[str, list[str]] = {}
    for i, (name, content_start, line_start) in enumerate(headings):
        if name == "disclaimer":
            continue
        next_line_start = headings[i + 1][2] if i + 1 < len(headings) else len(text)
        block = text[content_start:next_line_start]
        items = []
        for line in block.splitlines():
            line = line.strip()
            if not line:
                continue
            m = _BULLET_RE.match(line)
            if m:
                captured = m.group(1).strip()
                if captured and len(captured) > 3:
                    items.append(captured)
        items = _join_continuation_lines(items)
        if items:
            sections[name] = items
    return sections


def extract_findings_as_text(text: str) -> str | None:
    """Extract findings/impression as a single string (for reports without bullets)."""
    sections = extract_sections(text)
    parts = []
    for key in ("findings", "observations", "impression", "advice"):
        if key in sections:
            parts.extend(sections[key])
    return "\n".join(parts) if parts else None
