from datetime import datetime
from pydantic import BaseModel

class OCRUploadResponse(BaseModel):
    temp_id: str
    filename: str
    raw_text: str
    redacted_text: str | None = None
    page_count: int = 1
    ocr_confidence: float | None = None
    pii_patient_name: str | None = None
    pii_patient_id: str | None = None
    pii_age: str | None = None
    pii_gender: str | None = None
    pii_dob: str | None = None
    pii_phone: str | None = None
    pii_address: str | None = None
    pii_doctor_name: str | None = None
    pii_facility_name: str | None = None
    llm_report_type: str | None = None
    llm_report_date: str | None = None
    llm_observations: list[str] | None = None
    llm_extracted_fields: dict[str, str] | None = None
    llm_diagnosis: list[str] | None = None

class ReportConfirmRequest(BaseModel):
    temp_id: str
    raw_text: str
    redacted_text: str | None = None
    llm_model: str | None = None
    patient_name: str
    patient_id: str | None = None
    report_type: str
    report_date: str | None = None
    doctor_name: str | None = None
    facility_name: str | None = None
    extracted_fields: dict[str, str] | None = None
    patient_age: int | None = None
    patient_sex: str | None = None
    patient_dob: str | None = None
    patient_contact: str | None = None
    patient_mrn: str | None = None
    referring_physician: str | None = None
    report_patient_id: str | None = None
    report_age: str | None = None
    report_gender: str | None = None
    observations: list[str] | None = None
    diagnosis: list[str] | None = None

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
    observations: list[str] | None = None
    diagnosis: list[str] | None = None
    timestamp: datetime

class ReportResultResponse(BaseModel):
    id: str
    report_type: str
    report_date: str | None = None
    raw_text: str | None = None
    redacted_text: str | None = None
    llm_model: str | None = None
    extracted_fields: dict[str, str] | None = None
    doctor_name: str | None = None
    facility_name: str | None = None
    patient_id_text: str | None = None
    age_text: str | None = None
    gender: str | None = None
    observations: list[str] | None = None
    diagnosis: list[str] | None = None
    processed_at: datetime
    model_config = {"from_attributes": True}
