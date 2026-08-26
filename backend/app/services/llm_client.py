"""Google Gemini client for structured medical report processing."""

from __future__ import annotations

import json
import logging
import re

from app.config import settings

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-2.5-flash-lite"

SYSTEM_PROMPT = """\
You are a medical report structuring assistant. Given a redacted medical report, \
clean it up and extract structured information.

Your tasks:
1. Fix all spelling mistakes, OCR artifacts, and garbled text
2. Normalize medical terminology to standard forms
3. Clean up formatting — remove noise, headers/footers artifacts, repeated characters, broken words
4. Return a JSON object with these fields:

- report_type: one of "lab_panel", "discharge_summary", "referral_letter", "radiography", "other"
- report_date: ISO 8601 date string (YYYY-MM-DD), or null if not found
- observations: list of cleaned-up clinical findings as strings — rephrase for clarity, fix grammar, remove redundancy
- extracted_fields: dict mapping lab test names to their values with units (empty {} if not a lab report)
- diagnosis: list of disease/condition names (only for radiography reports, empty [] otherwise)

Output quality:
- Each observation/diagnosis should be concise and clinical — no fluff
- Fix OCR errors like "Iung" → "lung", " cardio- meqal in" → "cardiomegaly", "biiateral" → "bilateral"
- Expand abbreviations where helpful (e.g. "b/l" → "bilateral", "NAD" → "no abnormality detected")
- Use proper medical terminology

Rules:
- The text is redacted — PII placeholders like [PATIENT_NAME] are normal, ignore them.
- Return ONLY the JSON object, no markdown fences, no explanation.
- If a field is not applicable, use its empty default (null for date, [] for lists, {} for extracted_fields).
"""


def configure() -> None:
    import google.generativeai as genai

    api_key = settings.gemini_api_key
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable not set")
    genai.configure(api_key=api_key)


def structure_report(redacted_text: str) -> dict:
    """Send redacted text to Gemini and get structured report JSON."""
    import google.generativeai as genai

    configure()

    model = genai.GenerativeModel(
        MODEL_NAME,
        system_instruction=SYSTEM_PROMPT,
    )

    response = model.generate_content(redacted_text)
    raw = response.text.strip()

    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("LLM returned invalid JSON, falling back to defaults")
        result = {}

    return {
        "report_type": result.get("report_type", "other"),
        "report_date": result.get("report_date"),
        "observations": result.get("observations", []),
        "extracted_fields": result.get("extracted_fields", {}),
        "diagnosis": result.get("diagnosis", []),
    }
