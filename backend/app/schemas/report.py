from datetime import datetime
from pydantic import BaseModel

class OCRUploadResponse(BaseModel):
    """Returned after OCR extraction, before user confirmation."""
    temp_id: str                          # temp file reference for confirm step
    filename: str
    extracted_patient_name: str | None = None
    extracted_report_date: str | None = None
    extracted_report_type: str | None = None
    extracted_doctor_name: str | None = None
    extracted_facility_name: str | None = None
    extracted_fields: dict[str, str] | None = None
    raw_text: str
    page_count: int = 1
    ocr_confidence: float | None = None
    extracted_patient_id: str | None = None
    extracted_age: str | None = None
    extracted_gender: str | None = None
    observations: list[str] | None = None
    impression: list[str] | None = None
    advice: list[str] | None = None
    report_title: str | None = None

class ReportConfirmRequest(BaseModel):
    """User-verified fields sent back to persist."""
    temp_id: str
    patient_name: str
    patient_id: str | None = None        # link to existing patient, or create new
    report_type: str
    report_date: str | None = None
    doctor_name: str | None = None
    facility_name: str | None = None
    extracted_fields: dict[str, str] | None = None
    raw_text: str
    # optional patient demographics for new patients
    patient_age: int | None = None
    patient_sex: str | None = None
    patient_dob: str | None = None
    patient_contact: str | None = None
    patient_mrn: str | None = None
    referring_physician: str | None = None
    # new extracted fields
    report_patient_id: str | None = None
    report_age: str | None = None
    report_gender: str | None = None
    observations: list[str] | None = None
    impression: list[str] | None = None
    advice: list[str] | None = None

class ReportConfirmResponse(BaseModel):
    document_id: str
    patient_id: str
    patient_name: str
    report_type: str
    report_date: str | None = None
    doctor_name: str | None = None
    facility_name: str | None = None
    raw_text: str
    extracted_fields: dict[str, str] | None = None
    timestamp: datetime
    observations: list[str] | None = None
    impression: list[str] | None = None
    advice: list[str] | None = None

class ReportResultResponse(BaseModel):
    id: str
    report_type: str
    report_date: str | None = None
    raw_text: str | None = None
    extracted_fields: dict[str, str] | None = None
    doctor_name: str | None = None
    facility_name: str | None = None
    patient_id_text: str | None = None
    age_text: str | None = None
    gender: str | None = None
    processed_at: datetime
    observations: list[str] | None = None
    impression: list[str] | None = None
    advice: list[str] | None = None
    model_config = {"from_attributes": True}
