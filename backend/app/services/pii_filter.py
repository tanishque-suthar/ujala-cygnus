"""Regex-based PII extraction and redaction for medical reports.

Extracts identifiable fields (patient name, MRN, DOB, phone, address,
doctor name, facility name) and redacts them from text before sending
to an external LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_NAME_WORD = r"(?:[A-Z]\.|[A-Z][A-Za-z'\-]*)"

# ── Patterns ────────────────────────────────────────────────────────────────

_PATIENT_NAME_PATTERNS = [
    re.compile(r"patient\s*name\s*[:=\-]\s*-?\s*([^\n|]{2,60})", re.I),
    re.compile(r"patient\s+name\s*\|?\s*([^\n|]{2,60})", re.I),
    re.compile(r"name\s+of\s+(?:the\s+)?patient\s*[:=\-]\s*-?\s*([^\n|]{2,60})", re.I),
    re.compile(r"\bname\s*[:=\-]\s*-?\s*([^\n|]{2,60})", re.I),
]
_EXCLUDED_NAME_LABELS = re.compile(
    r"(?:hospital|doctor|physician|facility|clinic|laboratory|lab|report|test|drug|"
    r"company|institute|centre|center|brand|ward|department)"
)

_PATIENT_ID_RE = re.compile(
    r"patient\s*id\s*[:=\-]?\s*\|?\s*(\d+)"
    r"|mr\.?\s*no\.?\s*[:=\-]?\s*-?\s*(\d+)",
    re.I,
)

_AGE_SEX_RE = re.compile(
    r"age(?:/sex)?\s*[:=\-]?\s*\|?\s*(\d+\s*(?:years?|y|months?|m|days?|d)(?:\s+\d+\s*(?:years?|y|months?|m|days?|d))*)"
    r"(?:\s*[|/]\s*(M|F|Male|Female))?"
    r"(?:\s*(M|F)\b)?",
    re.I,
)
_STANDALONE_AGE_RE = re.compile(
    r"^(\d+\s*(?:years?|y|months?|m|days?|d)(?:\s+\d+\s*(?:years?|y|months?|m|days?|d))*)\s*(?:\||$)",
    re.I | re.M,
)
_GENDER_RE = re.compile(
    r"gender\s*[:=\-]?\s*\|?\s*(M|F|Male|Female)\b",
    re.I,
)

_DOB_RE = re.compile(
    r"(?:date\s+of\s+birth|dob|d\.o\.b\.?)\s*[:=\-]?\s*\|?\s*"
    r"(\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
    r"|\d{4}[-/.]\d{1,2}[-/.]\d{1,2}"
    r"|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}"
    r"|[A-Za-z]{3,9}\s+\d{1,2}\s+\d{4})",
    re.I,
)

_PHONE_RE = re.compile(
    r"(?:phone|tel|mobile|contact|cell)\s*[:=\-]?\s*\|?\s*"
    r"(\+?\d[\d\s\-\(\)]{7,15})",
    re.I,
)

_ADDRESS_RE = re.compile(
    r"(?:address|addr)\s*[:=\-]?\s*\|?\s*"
    r"([A-Za-z0-9][^\n]{5,80})",
    re.I,
)

_DOCTOR_RE = re.compile(
    r"(?<![a-z])(?:dr\.?|doctor|physician|consultant)[^\S\n]*[:=\-]?[^\S\n]*"
    r"(?:dr\.?[^\S\n]+)?(" + _NAME_WORD + r"(?:[^\S\n]+" + _NAME_WORD + r"){0,2})",
    re.I,
)
_REFF_BY_RE = re.compile(
    r"re(?:ff?|f)\s+by\.?:?\s*(?:dr\.?\s*)?(.+)",
    re.I,
)

_FACILITY_PATTERNS = [
    re.compile(
        r"(?:facility|hospital|clinic|centre|center|institute|laboratory|lab)\s*[:=\-]\s*"
        r"([A-Za-z][^\n|]{2,59})",
        re.I,
    ),
]
_FACILITY_SUFFIX_RE = re.compile(
    r"^[A-Z][A-Za-z0-9 .&'\-]{2,49}\b(?:hospital|clinic|diagnostics|center|centre|institute|"
    r"imaging|labs?|nursing home)\b\.?$",
    re.I,
)


# ── Extraction ──────────────────────────────────────────────────────────────

@dataclass
class PIIFields:
    patient_name: str | None = None
    patient_id: str | None = None
    age: str | None = None
    gender: str | None = None
    dob: str | None = None
    phone: str | None = None
    address: str | None = None
    doctor_name: str | None = None
    facility_name: str | None = None


def _first_match(patterns: list[re.Pattern], text: str) -> str | None:
    for pattern in patterns:
        for m in pattern.finditer(text):
            value = m.group(1).strip()
            if value.startswith((":", "-", "=", "|")) or not value:
                continue
            return value
    return None


def extract_pii(text: str) -> PIIFields:
    pii = PIIFields()

    # Patient name
    for pattern in _PATIENT_NAME_PATTERNS:
        for m in pattern.finditer(text):
            value = m.group(1).strip()
            if value.startswith((":", "-", "=", "|")) or not value:
                continue
            if value[0].isdigit():
                continue
            if pattern is _PATIENT_NAME_PATTERNS[-1]:
                context = text[max(0, m.start() - 40) : m.start()].lower()
                if _EXCLUDED_NAME_LABELS.search(context):
                    continue
            pii.patient_name = value
            break
        if pii.patient_name:
            break

    # Patient ID / MRN
    m = _PATIENT_ID_RE.search(text)
    if m:
        pii.patient_id = m.group(1) or m.group(2)

    # Age
    m = _AGE_SEX_RE.search(text)
    if m:
        pii.age = m.group(1).strip()
    else:
        m = _STANDALONE_AGE_RE.search(text)
        if m:
            pii.age = m.group(1).strip()

    # Gender
    m = _GENDER_RE.search(text)
    if m:
        g = m.group(1).upper()
        pii.gender = "M" if g.startswith("M") else "F"
    else:
        m = _AGE_SEX_RE.search(text)
        if m:
            g = (m.group(2) or m.group(3) or "").upper()
            if g:
                pii.gender = "M" if g.startswith("M") else "F"

    # DOB
    m = _DOB_RE.search(text)
    if m:
        pii.dob = m.group(1).strip()

    # Phone
    m = _PHONE_RE.search(text)
    if m:
        pii.phone = m.group(1).strip()

    # Address
    m = _ADDRESS_RE.search(text)
    if m:
        pii.address = m.group(1).strip().rstrip(".,;")

    # Doctor name
    m = _DOCTOR_RE.search(text)
    if m:
        pii.doctor_name = m.group(1).strip()
    else:
        m = _REFF_BY_RE.search(text)
        if m:
            name = m.group(1).strip().rstrip(".")
            name = re.sub(r"\s*\|.*$", "", name)
            pii.doctor_name = name.strip()

    # Facility name
    value = _first_match(_FACILITY_PATTERNS, text)
    if value:
        pii.facility_name = value
    else:
        for line in text.splitlines()[:6]:
            stripped = line.strip()
            if _FACILITY_SUFFIX_RE.match(stripped):
                pii.facility_name = stripped
                break

    return pii


# ── Redaction ──────────────────────────────────────────────────────────────

def _redact_value(text: str, value: str | None, placeholder: str) -> str:
    if not value or len(value) < 2:
        return text
    return re.sub(re.escape(value), placeholder, text, flags=re.IGNORECASE)


def redact_pii(text: str, pii: PIIFields) -> str:
    redacted = text
    redacted = _redact_value(redacted, pii.patient_name, "[PATIENT_NAME]")
    redacted = _redact_value(redacted, pii.patient_id, "[PATIENT_ID]")
    redacted = _redact_value(redacted, pii.dob, "[DOB]")
    redacted = _redact_value(redacted, pii.phone, "[PHONE]")
    redacted = _redact_value(redacted, pii.address, "[ADDRESS]")
    redacted = _redact_value(redacted, pii.doctor_name, "[DOCTOR_NAME]")
    redacted = _redact_value(redacted, pii.facility_name, "[FACILITY]")
    return redacted
