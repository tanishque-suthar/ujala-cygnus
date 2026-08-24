import io
import shutil
import uuid
import logging
from pathlib import Path
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.document import Document
from app.models.patient import Patient
from app.models.report_result import ReportResult
from app.schemas.report import OCRUploadResponse, ReportConfirmRequest, ReportConfirmResponse
from app.services import field_extractor, pii_filter, llm_client
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["reports"])

ALLOWED_MIMETYPES = {"image/jpeg", "image/png", "application/pdf"}
MAX_FILE_SIZE = 20 * 1024 * 1024

@router.post("/upload", response_model=OCRUploadResponse)
async def upload_report(request: Request, file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_MIMETYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large")

    temp_id = str(uuid.uuid4())
    ext = Path(file.filename or "").suffix
    temp_filename = f"{temp_id}{ext}"
    temp_path = settings.reports_dir / "temp" / temp_filename

    temp_path.parent.mkdir(parents=True, exist_ok=True)

    with open(temp_path, "wb") as f:
        f.write(file_bytes)

    ocr_service = request.app.state.ocr_service
    page_count = 1
    ocr_confidence = None

    if file.content_type == "application/pdf":
        raw_text, page_count, ocr_confidence = ocr_service.extract_from_pdf(file_bytes)
    else:
        image = Image.open(io.BytesIO(file_bytes))
        raw_text, ocr_confidence = ocr_service.extract_from_image(image)

    pii = pii_filter.extract_pii(raw_text)
    redacted_text = pii_filter.redact_pii(raw_text, pii)

    llm_output = {}
    try:
        llm_output = llm_client.structure_report(redacted_text)
    except Exception:
        logger.exception("LLM structuring failed, returning empty output")

    return OCRUploadResponse(
        temp_id=temp_id,
        filename=file.filename,
        raw_text=raw_text,
        redacted_text=redacted_text,
        page_count=page_count,
        ocr_confidence=ocr_confidence,
        pii_patient_name=pii.patient_name,
        pii_patient_id=pii.patient_id,
        pii_age=pii.age,
        pii_gender=pii.gender,
        pii_dob=pii.dob,
        pii_phone=pii.phone,
        pii_address=pii.address,
        pii_doctor_name=pii.doctor_name,
        pii_facility_name=pii.facility_name,
        llm_report_type=llm_output.get("report_type"),
        llm_report_date=llm_output.get("report_date"),
        llm_observations=llm_output.get("observations"),
        llm_extracted_fields=llm_output.get("extracted_fields"),
        llm_diagnosis=llm_output.get("diagnosis"),
    )

@router.post("/confirm", response_model=ReportConfirmResponse)
async def confirm_report(body: ReportConfirmRequest, db: AsyncSession = Depends(get_session)):
    temp_files = list((settings.reports_dir / "temp").glob(f"{body.temp_id}.*"))
    if not temp_files:
        raise HTTPException(status_code=404, detail="Temporary file not found")

    temp_path = temp_files[0]

    if body.patient_id:
        patient = (await db.execute(select(Patient).where(Patient.id == body.patient_id))).scalar_one_or_none()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
    else:
        patient = Patient(
            name=body.patient_name,
            age=body.patient_age,
            sex=body.patient_sex,
            date_of_birth=body.patient_dob,
            contact=body.patient_contact,
            mrn=body.patient_mrn,
            referring_physician=body.referring_physician
        )
        db.add(patient)
        await db.flush()

    document = Document(
        patient_id=patient.id,
        document_type="report",
        filename=temp_path.name,
        file_path=""
    )
    db.add(document)
    await db.flush()

    final_filename = f"{document.id}{temp_path.suffix}"
    final_path = settings.reports_dir / final_filename
    shutil.move(str(temp_path), str(final_path))

    document.file_path = f"reports/{final_filename}"

    report_result = ReportResult(
        document_id=document.id,
        report_type=body.report_type,
        report_date=body.report_date,
        raw_text=body.raw_text,
        redacted_text=body.redacted_text,
        llm_model=body.llm_model,
        extracted_fields=body.extracted_fields,
        doctor_name=body.doctor_name,
        facility_name=body.facility_name,
        patient_id_text=body.report_patient_id,
        age_text=body.report_age,
        gender=body.report_gender,
        observations=body.observations,
        diagnosis=body.diagnosis,
    )
    db.add(report_result)
    await db.commit()

    return ReportConfirmResponse(
        document_id=document.id,
        patient_id=patient.id,
        patient_name=patient.name,
        report_type=report_result.report_type,
        report_date=report_result.report_date,
        doctor_name=report_result.doctor_name,
        facility_name=report_result.facility_name,
        raw_text=report_result.raw_text or "",
        extracted_fields=report_result.extracted_fields,
        observations=report_result.observations,
        diagnosis=report_result.diagnosis,
        timestamp=datetime.now(timezone.utc),
    )

@router.get("/{document_id}/file")
async def get_report_file(document_id: str, db: AsyncSession = Depends(get_session)):
    document = (await db.execute(select(Document).where(Document.id == document_id, Document.document_type == "report"))).scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = Path(settings.uploads_dir) / document.file_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(file_path)
