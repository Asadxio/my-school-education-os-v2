import os
import re
import csv
import uuid
import hashlib
import time
import codecs
from datetime import datetime, UTC
from typing import Dict, List, Tuple, Any, Optional
from sqlalchemy.orm import Session
from openpyxl import load_workbook
from pydantic import BaseModel, Field, field_validator

from src.shared.events.outbox import OutboxMessage
from src.domain.onboarding.infrastructure.models import (
    BulkImportJobDB, BulkImportErrorDB, BulkImportProfileDB
)

# ── Reusable Pydantic Models for Import Validation ──

class StudentImportRow(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    gender: str = Field(..., min_length=1)
    class_name: str = Field(..., min_length=1)
    section_name: str = Field(..., min_length=1)
    admission_number: Optional[str] = None
    roll_number: Optional[str] = None
    parent_first_name: Optional[str] = None
    parent_last_name: Optional[str] = None
    parent_relationship: Optional[str] = None
    parent_email: Optional[str] = None
    parent_phone: Optional[str] = None
    parent_is_primary: Optional[bool] = False

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v):
        if v.upper() not in ["MALE", "FEMALE", "OTHER"]:
            raise ValueError("Gender must be one of MALE, FEMALE, or OTHER")
        return v.upper()

class StaffImportRow(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: str
    department: str = Field(..., min_length=1)
    designation: str = Field(..., min_length=1)
    role: str = Field(default="Teacher")

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v):
        if not v or not re.match(r"^[^@]+@[^@]+\.[^@]+$", v):
            raise ValueError("value is not a valid email address")
        return v

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        if v.upper() not in ["TEACHER", "ADMIN", "ACCOUNTANT", "REGISTRAR"]:
            raise ValueError("Role must be one of TEACHER, ADMIN, ACCOUNTANT, or REGISTRAR")
        return v

class AcademicsImportRow(BaseModel):
    academic_year_name: str = Field(..., min_length=1)
    start_date: str = Field(..., min_length=1)
    end_date: str = Field(..., min_length=1)
    campus_name: str = Field(..., min_length=1)
    campus_address: str = Field(..., min_length=1)
    campus_contact: str = Field(..., min_length=1)
    class_name: str = Field(..., min_length=1)
    section_name: str = Field(..., min_length=1)
    section_capacity: int = Field(default=30)
    subject_name: str = Field(..., min_length=1)
    subject_code: str = Field(..., min_length=1)
    subject_description: Optional[str] = None

class FeeImportRow(BaseModel):
    category_name: str = Field(..., min_length=1)
    category_description: Optional[str] = None
    plan_name: str = Field(..., min_length=1)
    plan_description: Optional[str] = None
    item_amount: float = Field(..., gte=0.0)
    item_due_date: str = Field(..., min_length=1)

# ── Bulk Import Service ──

class BulkImportService:
    DEFAULT_MAPPINGS = {
        "student": {
            "first name": "first_name",
            "last name": "last_name",
            "gender": "gender",
            "class": "class_name",
            "section": "section_name",
            "admission number": "admission_number",
            "roll number": "roll_number",
            "parent first name": "parent_first_name",
            "parent last name": "parent_last_name",
            "parent relation": "parent_relationship",
            "parent email": "parent_email",
            "parent phone": "parent_phone",
            "parent primary": "parent_is_primary",
        },
        "staff": {
            "first name": "first_name",
            "last name": "last_name",
            "email": "email",
            "department": "department",
            "designation": "designation",
            "role": "role",
        },
        "academics": {
            "academic year": "academic_year_name",
            "start date": "start_date",
            "end date": "end_date",
            "campus": "campus_name",
            "campus address": "campus_address",
            "campus phone": "campus_contact",
            "class": "class_name",
            "section": "section_name",
            "capacity": "section_capacity",
            "subject": "subject_name",
            "subject code": "subject_code",
            "subject desc": "subject_description",
        },
        "fee": {
            "fee category": "category_name",
            "fee description": "category_description",
            "fee plan": "plan_name",
            "plan description": "plan_description",
            "amount": "item_amount",
            "due date": "item_due_date",
        }
    }

    @classmethod
    def get_column_mappings(cls, db: Session, tenant_id: str, profile_name: Optional[str], entity_type: str) -> Dict[str, str]:
        """Resolves dynamic mapping dictionary from DB profiles or returns defaults."""
        if profile_name:
            profile = db.query(BulkImportProfileDB).filter_by(
                tenant_id=tenant_id, name=profile_name, entity_type=entity_type
            ).first()
            if profile:
                return profile.column_mappings
        return cls.DEFAULT_MAPPINGS.get(entity_type, {})

    @classmethod
    def parse_file_rows(cls, file_path: str, mime_type: str, mappings: Dict[str, str]) -> Tuple[List[Dict[str, Any]], List[str]]:
        """Parses the Excel or CSV file in a streaming fashion, applying column headers mapping."""
        rows = []
        headers = []

        is_excel = "spreadsheet" in mime_type or file_path.endswith(".xlsx")

        if is_excel:
            wb = load_workbook(file_path, read_only=True, data_only=True)
            sheet = wb.active
            iterator = sheet.iter_rows(values_only=True)
            try:
                header_row = next(iterator)
                if header_row:
                    headers = [str(h).strip().lower() for h in header_row if h is not None]
                for r_idx, row in enumerate(iterator):
                    if not any(row):
                        continue # Skip empty row
                    row_dict = {}
                    for h_idx, h_name in enumerate(headers):
                        if h_idx < len(row):
                            val = row[h_idx]
                            mapped_field = mappings.get(h_name)
                            if mapped_field:
                                row_dict[mapped_field] = val
                    rows.append(row_dict)
            finally:
                wb.close()
        else:
            # CSV Parsing
            with open(file_path, "rb") as bf:
                # Detect BOM and decode
                raw = bf.read(4)
                bf.seek(0)
                encoding = "utf-8"
                if raw.startswith(codecs.BOM_UTF8):
                    encoding = "utf-8-sig"
                
                reader = codecs.getreader(encoding)(bf, errors="ignore")
                csv_reader = csv.reader(reader)
                try:
                    header_row = next(csv_reader)
                    headers = [h.strip().lower() for h in header_row]
                    for row in csv_reader:
                        if not any(row):
                            continue
                        row_dict = {}
                        for h_idx, h_name in enumerate(headers):
                            if h_idx < len(row):
                                val = row[h_idx].strip()
                                mapped_field = mappings.get(h_name)
                                if mapped_field:
                                    row_dict[mapped_field] = val
                        rows.append(row_dict)
                except StopIteration:
                    pass

        return rows, headers

    @classmethod
    def validate_dataset(
        cls,
        db: Session,
        tenant_id: str,
        entity_type: str,
        rows: List[Dict[str, Any]],
        import_mode: str,
        conflict_resolution: str
    ) -> List[Dict[str, Any]]:
        """Executes Pydantic validation, duplicate checks, and cross-row validation layers."""
        errors = []
        seen_admissions = set()
        seen_emails = set()

        # Gather existing indexes dynamically from DB to detect duplicates without importing classes
        db_admissions = set()
        db_emails = set()

        if entity_type == "student":
            from sqlalchemy import text
            try:
                results = db.execute(text("SELECT admission_number FROM students_enrollment WHERE tenant_id = :tid"), {"tid": tenant_id}).fetchall()
                db_admissions = {r[0] for r in results if r[0]}
            except Exception:
                pass
        elif entity_type == "staff":
            from sqlalchemy import text
            try:
                results = db.execute(text("SELECT email FROM hr_employees WHERE tenant_id = :tid"), {"tid": tenant_id}).fetchall()
                db_emails = {r[0].lower() for r in results if r[0]}
            except Exception:
                pass

        # Layered validations per row
        for idx, row in enumerate(rows):
            row_num = idx + 2 # 1-indexed row, index 1 is header
            
            # 1. Pydantic validation layer
            pydantic_model = None
            if entity_type == "student":
                pydantic_model = StudentImportRow
            elif entity_type == "staff":
                pydantic_model = StaffImportRow
            elif entity_type == "academics":
                pydantic_model = AcademicsImportRow
            elif entity_type == "fee":
                pydantic_model = FeeImportRow

            if pydantic_model:
                try:
                    pydantic_model(**row)
                except Exception as ve:
                    for error in ve.errors():
                        field = ".".join(str(l) for l in error["loc"])
                        errors.append({
                            "row_index": row_num,
                            "row_identifier": row.get("admission_number") or row.get("email") or f"Row {row_num}",
                            "column_name": field,
                            "invalid_value": str(row.get(field)),
                            "error_message": error["msg"],
                            "suggested_fix": f"Provide a valid {field} matching standard requirements."
                        })

            # 2. Cross-row & database duplication validation layer
            if entity_type == "student":
                adm = row.get("admission_number")
                if adm:
                    if adm in seen_admissions:
                        errors.append({
                            "row_index": row_num,
                            "row_identifier": adm,
                            "column_name": "admission_number",
                            "invalid_value": adm,
                            "error_message": "Duplicate admission number within spreadsheet",
                            "suggested_fix": "Assign a unique admission number."
                        })
                    seen_admissions.add(adm)

                    if adm in db_admissions and conflict_resolution == "ABORT":
                        errors.append({
                            "row_index": row_num,
                            "row_identifier": adm,
                            "column_name": "admission_number",
                            "invalid_value": adm,
                            "error_message": "Admission number already exists in DB",
                            "suggested_fix": "Change the conflict resolution policy or update record details."
                        })

            elif entity_type == "staff":
                email = str(row.get("email") or "").strip().lower()
                if email:
                    if email in seen_emails:
                        errors.append({
                            "row_index": row_num,
                            "row_identifier": email,
                            "column_name": "email",
                            "invalid_value": email,
                            "error_message": "Duplicate email address within spreadsheet",
                            "suggested_fix": "Provide a unique email address."
                        })
                    seen_emails.add(email)

                    if email in db_emails and conflict_resolution == "ABORT":
                        errors.append({
                            "row_index": row_num,
                            "row_identifier": email,
                            "column_name": "email",
                            "invalid_value": email,
                            "error_message": "Email address already exists in DB",
                            "suggested_fix": "Change conflict resolution to MERGE or UPSERT."
                        })

        return errors

    @classmethod
    def execute_dry_run(
        cls,
        db: Session,
        tenant_id: str,
        job_id: str,
        file_path: str,
        mime_type: str,
        entity_type: str,
        profile_name: Optional[str]
    ) -> Tuple[int, int, int]:
        """Runs the file through validation and logs row-level errors into the errors table."""
        mappings = cls.get_column_mappings(db, tenant_id, profile_name, entity_type)
        rows, headers = cls.parse_file_rows(file_path, mime_type, mappings)

        job = db.query(BulkImportJobDB).filter_by(id=job_id).first()
        if not job:
            return 0, 0, 0

        job.total_rows = len(rows)
        db.flush()

        # Run Validation
        errors = cls.validate_dataset(
            db, tenant_id, entity_type, rows, job.import_mode, "ABORT"
        )

        # Bulk write validation errors
        for err in errors:
            db_err = BulkImportErrorDB(
                tenant_id=tenant_id,
                job_id=job_id,
                row_index=err["row_index"],
                row_identifier=err["row_identifier"],
                column_name=err["column_name"],
                invalid_value=str(err["invalid_value"]),
                error_message=err["error_message"],
                suggested_fix=err["suggested_fix"]
            )
            db.add(db_err)

        job.error_count = len(errors)
        job.processed_rows = len(rows)
        job.status = "COMPLETED"
        db.commit()

        return len(rows), len(errors), 0

    @classmethod
    def execute_commit_import(
        cls,
        db: Session,
        tenant_id: str,
        job_id: str,
        file_path: str,
        mime_type: str,
        entity_type: str,
        profile_name: Optional[str]
    ) -> Tuple[int, int]:
        """Performs transactional commit of import records, handling database updates or insertions."""
        mappings = cls.get_column_mappings(db, tenant_id, profile_name, entity_type)
        rows, headers = cls.parse_file_rows(file_path, mime_type, mappings)

        job = db.query(BulkImportJobDB).filter_by(id=job_id).first()
        if not job:
            return 0, 0

        job.total_rows = len(rows)
        db.flush()

        errors = cls.validate_dataset(
            db, tenant_id, entity_type, rows, job.import_mode, job.import_mode
        )
        if errors:
            # If any validation fails, abort the transaction and mark the job failed
            for err in errors:
                db_err = BulkImportErrorDB(
                    tenant_id=tenant_id,
                    job_id=job_id,
                    row_index=err["row_index"],
                    row_identifier=err["row_identifier"],
                    column_name=err["column_name"],
                    invalid_value=str(err["invalid_value"]),
                    error_message=err["error_message"],
                    suggested_fix=err["suggested_fix"]
                )
                db.add(db_err)
            job.status = "FAILED"
            job.error_count = len(errors)
            db.commit()
            return 0, len(errors)

        # Write BulkImportRequested event to outbox
        event_id = str(uuid.uuid4())
        payload = {
            "job_id": job_id,
            "tenant_id": tenant_id,
            "entity_type": entity_type,
            "rows": rows,
            "import_mode": job.import_mode,
            "occurred_at": datetime.now(UTC).isoformat()
        }
        metadata_dict = {
            "event_id": event_id,
            "correlation_id": str(uuid.uuid4()),
            "causation_id": None,
            "aggregate_id": job_id,
            "tenant_id": tenant_id,
            "organization_id": None,
            "occurred_at": datetime.now(UTC).isoformat(),
            "version": "v1",
            "event_version": "v1",
            "schema_version": "1.0.0",
            "producer": "onboarding_service",
            "owner": "onboarding_team",
            "consumers": ["students", "hr", "academics", "finance"],
            "schema_location": ""
        }
        outbox_payload = {
            "topic": "onboarding.import",
            "event_type": "BulkImportRequested",
            "metadata": metadata_dict,
            "payload": payload
        }
        msg = OutboxMessage(
            id=event_id,
            topic="onboarding.import",
            event_type="BulkImportRequested",
            payload=outbox_payload
        )
        db.add(msg)
        
        job.status = "PROCESSING"
        db.commit()

        return len(rows), 0
