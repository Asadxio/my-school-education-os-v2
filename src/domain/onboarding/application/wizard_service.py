import os
import re
import logging
import uuid
import secrets
import string
from datetime import datetime, UTC, timedelta
from typing import Dict, List, Tuple, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.domain.onboarding.infrastructure.models import (
    OnboardingSessionDB, OnboardingStepDB, WizardAttachmentDB,
    WizardAuditDB, OnboardingAnalyticsDB, SchoolProfileConfigDB,
    AcademicYearConfigDB, AcademicTermConfigDB, AcademicSemesterConfigDB,
    AcademicSessionConfigDB, AcademicHolidayConfigDB, CampusConfigDB,
    BuildingConfigDB, BlockConfigDB, FloorConfigDB, RoomLocationConfigDB,
    ClassConfigDB, SectionConfigDB, SubjectConfigDB, SubjectGroupConfigDB,
    SubjectGroupMappingConfigDB, PrincipalConfigDB, TeacherConfigDB,
    StudentConfigDB, ParentConfigDB, FeeCategoryConfigDB, FeePlanConfigDB,
    FeePlanItemConfigDB, PlatformSettingDB, PlatformBrandingDB
)
from src.domain.super_admin.infrastructure.models import TenantRegistryDB
from src.shared.events.outbox import OutboxMessage
from src.domain.onboarding.presentation.keycloak_client import KeycloakAdminClient
from src.domain.onboarding.application.validation import OnboardingValidationRegistry

logger = logging.getLogger(__name__)


def _generate_temp_password() -> str:
    """Generate a secure temporary password for new accounts."""
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    return "".join(secrets.choice(alphabet) for _ in range(16))


class LockConflictError(Exception):
    def __init__(self, message: str, active_editor: str):
        super().__init__(message)
        self.active_editor = active_editor

class StepValidationError(Exception):
    def __init__(self, message: str, errors: List[Dict[str, str]]):
        super().__init__(message)
        self.errors = errors

class OnboardingWizardService:
    
    @staticmethod
    def create_session(db: Session, school_name: str, school_email: str, owner_user_id: str) -> OnboardingSessionDB:
        # Check if active session exists
        existing = db.query(OnboardingSessionDB).filter_by(school_email=school_email).first()
        if existing:
            return existing
            
        session = OnboardingSessionDB(
            school_name=school_name,
            school_email=school_email,
            owner_user_id=owner_user_id,
            status="IN_PROGRESS",
            current_step=1,
            completion_percentage=0.0,
            draft_version=1
        )
        db.add(session)
        db.flush()
        
        # Initialize steps 1 to 10
        for step_num in range(1, 11):
            step = OnboardingStepDB(
                session_id=session.id,
                step_number=step_num,
                is_completed=False,
                is_skipped=False
            )
            db.add(step)
            
        # Log analytics
        analytics = OnboardingAnalyticsDB(
            session_id=session.id,
            event_name="WIZARD_STARTED",
            step_number=1,
            event_metadata={"owner_user_id": owner_user_id}
        )
        db.add(analytics)
        db.commit()
        return session

    @classmethod
    def get_session(cls, db: Session, session_id: str) -> Optional[OnboardingSessionDB]:
        return db.query(OnboardingSessionDB).filter_by(id=session_id).first()

    @classmethod
    def acquire_lock(cls, db: Session, session_id: str, user_id: str, username: str = "Editor") -> OnboardingSessionDB:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
            
        now = datetime.now(UTC).replace(tzinfo=None)
        # Lock timeout of 5 minutes
        if session.locked_by_user_id and session.locked_by_user_id != user_id:
            if session.lock_heartbeat_at and (now - session.lock_heartbeat_at) < timedelta(minutes=5):
                raise LockConflictError(
                    f"Session is currently locked by {session.active_editor}.",
                    session.active_editor
                )
                
        session.locked_by_user_id = user_id
        session.lock_heartbeat_at = now
        session.active_editor = username
        db.commit()
        return session

    @classmethod
    def renew_lock_heartbeat(cls, db: Session, session_id: str, user_id: str) -> bool:
        session = cls.get_session(db, session_id)
        if not session or session.locked_by_user_id != user_id:
            return False
        session.lock_heartbeat_at = datetime.now(UTC).replace(tzinfo=None)
        db.commit()
        return True

    @classmethod
    def release_lock(cls, db: Session, session_id: str, user_id: str) -> bool:
        session = cls.get_session(db, session_id)
        if not session or session.locked_by_user_id != user_id:
            return False
        session.locked_by_user_id = None
        session.lock_heartbeat_at = None
        session.active_editor = None
        db.commit()
        return True

    @classmethod
    def generate_resume_token(cls, db: Session, session_id: str) -> str:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
        token = str(uuid.uuid4())
        session.resume_token = token
        session.resume_token_expires_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=24)
        db.commit()
        return token

    @classmethod
    def verify_resume_token(cls, db: Session, token: str) -> Optional[OnboardingSessionDB]:
        session = db.query(OnboardingSessionDB).filter_by(resume_token=token).first()
        if not session:
            return None
        now = datetime.now(UTC).replace(tzinfo=None)
        if session.resume_token_expires_at and session.resume_token_expires_at < now:
            return None
        return session

    @classmethod
    def save_step(cls, db: Session, session_id: str, step_number: int, data: Dict[str, Any], user_id: str, reason: str = None) -> OnboardingSessionDB:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
            
        # Lock check
        now = datetime.now(UTC).replace(tzinfo=None)
        if session.locked_by_user_id and session.locked_by_user_id != user_id:
            if session.lock_heartbeat_at and (now - session.lock_heartbeat_at) < timedelta(minutes=5):
                raise LockConflictError(
                    f"Session is currently locked by {session.active_editor}.",
                    session.active_editor
                )

        # Validate step data
        is_valid, validation_errors = cls._validate_step_data(step_number, data)
        if not is_valid:
            # Log validation failure analytics
            analytics = OnboardingAnalyticsDB(
                session_id=session.id,
                event_name="VALIDATION_FAILURE",
                step_number=step_number,
                event_metadata={"errors": validation_errors}
            )
            db.add(analytics)
            db.commit()
            raise StepValidationError("Validation failed for step.", validation_errors)

        # Cache before state
        before_state = cls._serialize_step_data(db, session_id, step_number)

        # Save configuration
        cls._persist_step_data(db, session_id, step_number, data)

        # Update step status
        step = db.query(OnboardingStepDB).filter_by(session_id=session_id, step_number=step_number).first()
        if step:
            step.is_completed = True
            step.completed_at = now
            
        # Calculate completion percentage
        completed_count = db.query(OnboardingStepDB).filter_by(session_id=session_id, is_completed=True).count()
        session.completion_percentage = (completed_count / 10.0) * 100.0
        
        # Advance current step if saving current or past step
        if step_number == session.current_step and session.current_step < 10:
            session.current_step += 1

        # Audit and draft version increment
        parent_version = session.draft_version
        session.draft_version += 1
        session.last_updated_at = now
        
        after_state = cls._serialize_step_data(db, session_id, step_number)
        
        audit = WizardAuditDB(
            session_id=session_id,
            actor=user_id,
            action=f"SAVE_STEP_{step_number}",
            before_state=before_state,
            after_state=after_state,
            change_reason=reason or f"Saved step {step_number} configurations",
            draft_version=session.draft_version,
            parent_version=parent_version,
            correlation_id=str(uuid.uuid4())
        )
        db.add(audit)
        
        analytics = OnboardingAnalyticsDB(
            session_id=session_id,
            event_name="STEP_COMPLETED",
            step_number=step_number,
            event_metadata={"draft_version": session.draft_version}
        )
        db.add(analytics)
        db.commit()
        return session

    @classmethod
    def undo_last_change(cls, db: Session, session_id: str, user_id: str) -> OnboardingSessionDB:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
            
        last_audit = db.query(WizardAuditDB).filter_by(session_id=session_id).order_by(desc(WizardAuditDB.timestamp)).first()
        if not last_audit or not last_audit.parent_version:
            raise ValueError("No changes to undo.")
            
        return cls.restore_version(db, session_id, last_audit.parent_version, user_id)

    @classmethod
    def restore_version(cls, db: Session, session_id: str, target_version: int, user_id: str) -> OnboardingSessionDB:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
            
        audit = db.query(WizardAuditDB).filter_by(session_id=session_id, draft_version=target_version).first()
        if not audit:
            raise ValueError(f"Version {target_version} not found in audit trail.")
            
        # Revert database records to audit.before_state or target state
        if audit.before_state:
            # Identify which step this audit pertains to
            action_prefix = "SAVE_STEP_"
            if audit.action.startswith(action_prefix):
                step_num = int(audit.action[len(action_prefix):])
                cls._persist_step_data(db, session_id, step_num, audit.before_state)
                
        # Record new audit for restoration
        now = datetime.now(UTC).replace(tzinfo=None)
        parent_version = session.draft_version
        session.draft_version += 1
        session.last_updated_at = now
        
        new_audit = WizardAuditDB(
            session_id=session_id,
            actor=user_id,
            action="RESTORE_VERSION",
            before_state=None,
            after_state=audit.before_state,
            change_reason=f"Restored session to version {target_version}",
            draft_version=session.draft_version,
            parent_version=parent_version,
            correlation_id=str(uuid.uuid4())
        )
        db.add(new_audit)
        db.commit()
        return session

    @classmethod
    def get_version_history(cls, db: Session, session_id: str) -> List[Dict[str, Any]]:
        audits = db.query(WizardAuditDB).filter_by(session_id=session_id).order_by(desc(WizardAuditDB.timestamp)).all()
        return [{
            "id": a.id,
            "actor": a.actor,
            "action": a.action,
            "change_reason": a.change_reason,
            "draft_version": a.draft_version,
            "parent_version": a.parent_version,
            "timestamp": a.timestamp.isoformat() if a.timestamp else None
        } for a in audits]

    @classmethod
    def get_step_draft(cls, db: Session, session_id: str, step_number: int) -> Dict[str, Any]:
        return cls._serialize_step_data(db, session_id, step_number)

    @classmethod
    def get_checklist(cls, db: Session, session_id: str) -> Dict[str, Any]:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
            
        steps = db.query(OnboardingStepDB).filter_by(session_id=session_id).order_by(OnboardingStepDB.step_number).all()
        checklist_items = []
        is_ready = True
        
        for step in steps:
            serialized = cls._serialize_step_data(db, session_id, step.step_number)
            is_valid, errors = cls._validate_step_data(step.step_number, serialized)
            if not is_valid or not step.is_completed:
                is_ready = False
                
            checklist_items.append({
                "step_number": step.step_number,
                "is_completed": step.is_completed,
                "is_valid": is_valid,
                "errors": errors
            })
            
        return {
            "session_id": session_id,
            "is_ready_for_activation": is_ready,
            "completion_percentage": session.completion_percentage,
            "steps": checklist_items
        }

    # ── Step-Specific Helper Functions ────────────────────────────────────────

    @staticmethod
    def _validate_step_data(step_number: int, data: Dict[str, Any]) -> Tuple[bool, List[Dict[str, str]]]:
        if step_number == 1:
            return OnboardingValidationRegistry.validate_school_profile(data)
        elif step_number == 2:
            return OnboardingValidationRegistry.validate_academics(data)
        elif step_number == 3:
            return OnboardingValidationRegistry.validate_campuses(data)
        elif step_number == 4:
            return OnboardingValidationRegistry.validate_classes(data)
        elif step_number == 5:
            return OnboardingValidationRegistry.validate_subjects(data)
        elif step_number == 6:
            return OnboardingValidationRegistry.validate_principal(data)
        elif step_number == 7:
            return OnboardingValidationRegistry.validate_teachers(data)
        elif step_number == 8:
            return OnboardingValidationRegistry.validate_students(data)
        elif step_number == 9:
            return OnboardingValidationRegistry.validate_parents(data)
        elif step_number == 10:
            return OnboardingValidationRegistry.validate_fees(data)
        return False, [{"field": "step", "code": "INVALID_STEP", "message": "Unknown wizard step number."}]

    @staticmethod
    def _serialize_step_data(db: Session, session_id: str, step_number: int) -> Dict[str, Any]:
        if step_number == 1:
            profile = db.query(SchoolProfileConfigDB).filter_by(session_id=session_id).first()
            if not profile:
                return {}
            return {
                "school_name": profile.school_name,
                "display_name": profile.display_name,
                "school_type": profile.school_type,
                "board": profile.board,
                "medium": profile.medium,
                "email": profile.email,
                "phone": profile.phone,
                "address": profile.address,
                "timezone": profile.timezone,
                "country": profile.country,
                "state": profile.state,
                "city": profile.city
            }
        elif step_number == 2:
            years = db.query(AcademicYearConfigDB).filter_by(session_id=session_id).all()
            result = []
            for y in years:
                terms = db.query(AcademicTermConfigDB).filter_by(academic_year_config_id=y.id).all()
                result.append({
                    "name": y.name,
                    "start_date": y.start_date.isoformat() if y.start_date else None,
                    "end_date": y.end_date.isoformat() if y.end_date else None,
                    "terms": [{"name": t.name, "start_date": t.start_date.isoformat(), "end_date": t.end_date.isoformat()} for t in terms]
                })
            return {"years": result}
        elif step_number == 3:
            campuses = db.query(CampusConfigDB).filter_by(session_id=session_id).all()
            return {
                "campuses": [{
                    "id": c.id,
                    "name": c.name,
                    "address": c.address,
                    "contact_info": c.contact_info
                } for c in campuses]
            }
        elif step_number == 4:
            classes = db.query(ClassConfigDB).filter_by(session_id=session_id).all()
            result = []
            for c in classes:
                sections = db.query(SectionConfigDB).filter_by(class_config_id=c.id).all()
                result.append({
                    "name": c.name,
                    "campus_config_id": c.campus_config_id,
                    "sections": [{"name": s.name, "capacity": s.capacity} for s in sections]
                })
            return {"classes": result}
        elif step_number == 5:
            subjects = db.query(SubjectConfigDB).filter_by(session_id=session_id).all()
            return {
                "subjects": [{
                    "name": s.name,
                    "code": s.code,
                    "description": s.description,
                    "is_elective": s.is_elective
                } for s in subjects]
            }
        elif step_number == 6:
            p = db.query(PrincipalConfigDB).filter_by(session_id=session_id).first()
            if not p:
                return {}
            return {
                "name": p.name,
                "email": p.email,
                "phone": p.phone,
                "password": p.password
            }
        elif step_number == 7:
            teachers = db.query(TeacherConfigDB).filter_by(session_id=session_id).all()
            return {
                "teachers": [{
                    "first_name": t.first_name,
                    "last_name": t.last_name,
                    "email": t.email,
                    "department": t.department,
                    "designation": t.designation
                } for t in teachers]
            }
        elif step_number == 8:
            students = db.query(StudentConfigDB).filter_by(session_id=session_id).all()
            return {
                "students": [{
                    "id": s.id,
                    "first_name": s.first_name,
                    "last_name": s.last_name,
                    "gender": s.gender,
                    "class_name": s.class_name,
                    "section_name": s.section_name,
                    "admission_number": s.admission_number,
                    "roll_number": s.roll_number,
                    "student_code": s.student_code
                } for s in students]
            }
        elif step_number == 9:
            parents = db.query(ParentConfigDB).filter_by(session_id=session_id).all()
            return {
                "parents": [{
                    "student_config_id": p.student_config_id,
                    "first_name": p.first_name,
                    "last_name": p.last_name,
                    "relationship_type": p.relationship_type,
                    "phone": p.phone,
                    "email": p.email,
                    "is_primary": p.is_primary
                } for p in parents]
            }
        elif step_number == 10:
            cats = db.query(FeeCategoryConfigDB).filter_by(session_id=session_id).all()
            plans = db.query(FeePlanConfigDB).filter_by(session_id=session_id).all()
            serialized_plans = []
            for p in plans:
                items = db.query(FeePlanItemConfigDB).filter_by(fee_plan_config_id=p.id).all()
                serialized_plans.append({
                    "name": p.name,
                    "description": p.description,
                    "items": [{
                        "fee_category_config_id": i.fee_category_config_id,
                        "amount": i.amount,
                        "due_date": i.due_date.isoformat() if i.due_date else None
                    } for i in items]
                })
            return {
                "categories": [{"id": c.id, "name": c.name, "description": c.description} for c in cats],
                "plans": serialized_plans
            }
        return {}

    @classmethod
    def _persist_step_data(cls, db: Session, session_id: str, step_number: int, data: Dict[str, Any]) -> None:
        if step_number == 1:
            profile = db.query(SchoolProfileConfigDB).filter_by(session_id=session_id).first()
            if not profile:
                profile = SchoolProfileConfigDB(session_id=session_id)
                db.add(profile)
            profile.school_name = data["school_name"]
            profile.display_name = data["display_name"]
            profile.school_type = data["school_type"]
            profile.board = data["board"]
            profile.medium = data["medium"]
            profile.email = data["email"]
            profile.phone = data["phone"]
            profile.address = data["address"]
            profile.timezone = data["timezone"]
            profile.country = data["country"]
            profile.state = data["state"]
            profile.city = data["city"]
            
        elif step_number == 2:
            # Cascade deletion of previous configurations
            years = db.query(AcademicYearConfigDB).filter_by(session_id=session_id).all()
            for y in years:
                db.delete(y)
            db.flush()
            
            for ydata in data.get("years", []):
                y = AcademicYearConfigDB(
                    session_id=session_id,
                    name=ydata["name"],
                    start_date=datetime.fromisoformat(ydata["start_date"]),
                    end_date=datetime.fromisoformat(ydata["end_date"])
                )
                db.add(y)
                db.flush()
                for tdata in ydata.get("terms", []):
                    t = AcademicTermConfigDB(
                        academic_year_config_id=y.id,
                        name=tdata["name"],
                        start_date=datetime.fromisoformat(tdata["start_date"]),
                        end_date=datetime.fromisoformat(tdata["end_date"])
                    )
                    db.add(t)
                    
        elif step_number == 3:
            campuses = db.query(CampusConfigDB).filter_by(session_id=session_id).all()
            for c in campuses:
                db.delete(c)
            db.flush()
            
            for cdata in data.get("campuses", []):
                c = CampusConfigDB(
                    session_id=session_id,
                    name=cdata["name"],
                    address=cdata["address"],
                    contact_info=cdata.get("contact_info")
                )
                db.add(c)
                
        elif step_number == 4:
            classes = db.query(ClassConfigDB).filter_by(session_id=session_id).all()
            for c in classes:
                db.delete(c)
            db.flush()
            
            for cdata in data.get("classes", []):
                # Ensure we resolve campus_config_id (e.g. use first campus if not provided)
                campus_id = cdata.get("campus_config_id")
                if not campus_id:
                    campus = db.query(CampusConfigDB).filter_by(session_id=session_id).first()
                    campus_id = campus.id if campus else "default_campus"
                    
                c = ClassConfigDB(
                    session_id=session_id,
                    campus_config_id=campus_id,
                    name=cdata["name"]
                )
                db.add(c)
                db.flush()
                for sdata in cdata.get("sections", []):
                    s = SectionConfigDB(
                        class_config_id=c.id,
                        name=sdata["name"],
                        capacity=sdata.get("capacity", 30)
                    )
                    db.add(s)
                    
        elif step_number == 5:
            subjects = db.query(SubjectConfigDB).filter_by(session_id=session_id).all()
            for s in subjects:
                db.delete(s)
            db.flush()
            
            for sdata in data.get("subjects", []):
                s = SubjectConfigDB(
                    session_id=session_id,
                    name=sdata["name"],
                    code=sdata["code"],
                    description=sdata.get("description"),
                    is_elective=sdata.get("is_elective", False)
                )
                db.add(s)
                
        elif step_number == 6:
            p = db.query(PrincipalConfigDB).filter_by(session_id=session_id).first()
            if not p:
                p = PrincipalConfigDB(session_id=session_id)
                db.add(p)
            p.name = data["name"]
            p.email = data["email"]
            p.phone = data["phone"]
            p.password = data["password"]
            
        elif step_number == 7:
            teachers = db.query(TeacherConfigDB).filter_by(session_id=session_id).all()
            for t in teachers:
                db.delete(t)
            db.flush()
            
            for tdata in data.get("teachers", []):
                t = TeacherConfigDB(
                    session_id=session_id,
                    first_name=tdata["first_name"],
                    last_name=tdata["last_name"],
                    email=tdata["email"],
                    department=tdata["department"],
                    designation=tdata["designation"]
                )
                db.add(t)
                
        elif step_number == 8:
            students = db.query(StudentConfigDB).filter_by(session_id=session_id).all()
            for s in students:
                db.delete(s)
            db.flush()
            
            for sdata in data.get("students", []):
                s = StudentConfigDB(
                    session_id=session_id,
                    first_name=sdata["first_name"],
                    last_name=sdata["last_name"],
                    gender=sdata["gender"],
                    class_name=sdata["class_name"],
                    section_name=sdata["section_name"],
                    admission_number=sdata.get("admission_number"),
                    roll_number=sdata.get("roll_number"),
                    student_code=sdata.get("student_code")
                )
                db.add(s)
                
        elif step_number == 9:
            parents = db.query(ParentConfigDB).filter_by(session_id=session_id).all()
            for p in parents:
                db.delete(p)
            db.flush()
            
            for pdata in data.get("parents", []):
                student_id = pdata.get("student_config_id")
                if not student_id and pdata.get("student_index") is not None:
                    # Resolve student_config_id via index query in same session
                    session_students = db.query(StudentConfigDB).filter_by(session_id=session_id).all()
                    idx = int(pdata["student_index"])
                    if idx < len(session_students):
                        student_id = session_students[idx].id
                        
                if not student_id:
                    # Fallback to first student or dummy id to maintain constraint
                    s = db.query(StudentConfigDB).filter_by(session_id=session_id).first()
                    student_id = s.id if s else "default_student_link"
                    
                p = ParentConfigDB(
                    session_id=session_id,
                    student_config_id=student_id,
                    first_name=pdata["first_name"],
                    last_name=pdata["last_name"],
                    relationship_type=pdata["relationship_type"],
                    phone=pdata["phone"],
                    email=pdata["email"],
                    is_primary=pdata.get("is_primary", False)
                )
                db.add(p)
                
        elif step_number == 10:
            cats = db.query(FeeCategoryConfigDB).filter_by(session_id=session_id).all()
            for c in cats:
                db.delete(c)
            plans = db.query(FeePlanConfigDB).filter_by(session_id=session_id).all()
            for p in plans:
                db.delete(p)
            db.flush()
            
            cat_map = {}
            for cdata in data.get("categories", []):
                c = FeeCategoryConfigDB(
                    session_id=session_id,
                    name=cdata["name"],
                    description=cdata.get("description")
                )
                db.add(c)
                db.flush()
                # If a client-side temporary ID exists, map it
                if cdata.get("id"):
                    cat_map[cdata["id"]] = c.id
                    
            for pdata in data.get("plans", []):
                p = FeePlanConfigDB(
                    session_id=session_id,
                    name=pdata["name"],
                    description=pdata.get("description")
                )
                db.add(p)
                db.flush()
                for idata in pdata.get("items", []):
                    cat_id = idata.get("fee_category_config_id")
                    # Resolve to mapped ID if matched
                    resolved_cat_id = cat_map.get(cat_id, cat_id)
                    if not resolved_cat_id:
                        # Fallback
                        cat_fallback = db.query(FeeCategoryConfigDB).filter_by(session_id=session_id).first()
                        resolved_cat_id = cat_fallback.id if cat_fallback else "default_cat"
                        
                    item = FeePlanItemConfigDB(
                        fee_plan_config_id=p.id,
                        fee_category_config_id=resolved_cat_id,
                        amount=float(idata["amount"]),
                        due_date=datetime.fromisoformat(idata["due_date"])
                    )
                    db.add(item)

    @classmethod
    def save_attachment(cls, db: Session, session_id: str, step_number: int, file_name: str, file_size: int, content_type: str, storage_path: str, uploader_user_id: str) -> WizardAttachmentDB:
        # Create attachment record
        attachment = WizardAttachmentDB(
            session_id=session_id,
            step_number=step_number,
            file_name=file_name,
            file_size=file_size,
            content_type=content_type,
            storage_path=storage_path,
            uploader_user_id=uploader_user_id,
            uploaded_at=datetime.now(UTC).replace(tzinfo=None)
        )
        db.add(attachment)
        
        # Log analytics
        analytics = OnboardingAnalyticsDB(
            session_id=session_id,
            event_name="ATTACHMENT_UPLOADED",
            step_number=step_number,
            event_metadata={"file_name": file_name, "file_size": file_size}
        )
        db.add(analytics)
        db.commit()
        return attachment

    @classmethod
    def delete_attachment(cls, db: Session, attachment_id: str, user_id: str) -> bool:
        attachment = db.query(WizardAttachmentDB).filter_by(id=attachment_id).first()
        if not attachment:
            return False
        
        db.delete(attachment)
        db.commit()
        return True

    @classmethod
    def finish_onboarding(cls, db: Session, session_id: str, user_id: str) -> str:
        session = cls.get_session(db, session_id)
        if not session:
            raise ValueError("Onboarding session not found.")
        
        # 1. Run checklist
        checklist = cls.get_checklist(db, session_id)
        if not checklist["is_ready_for_activation"]:
            raise ValueError("Onboarding session is not ready for activation. All steps must be valid and completed.")
            
        now = datetime.now(UTC).replace(tzinfo=None)
        
        # 2. Check lock
        if session.locked_by_user_id and session.locked_by_user_id != user_id:
            if session.lock_heartbeat_at and (now - session.lock_heartbeat_at) < timedelta(minutes=5):
                raise LockConflictError(
                    f"Session is currently locked by {session.active_editor}.",
                    session.active_editor
                )

        # 3. Create Tenant Registry
        profile = db.query(SchoolProfileConfigDB).filter_by(session_id=session_id).first()
        if not profile:
            raise ValueError("School profile not found.")
            
        tenant_slug = profile.school_name.lower().replace(" ", "-")
        tenant_slug = re.sub(r'[^a-z0-9\-]', '', tenant_slug)
        existing = db.query(TenantRegistryDB).filter_by(slug=tenant_slug).first()
        if existing:
            tenant_slug = f"{tenant_slug}-{str(uuid.uuid4())[:6]}"
            
        tenant_id = str(uuid.uuid4())
        
        registry = TenantRegistryDB(
            tenant_id=tenant_id,
            slug=tenant_slug,
            display_name=profile.display_name,
            legal_name=profile.school_name,
            status="ACTIVE",
            created_at=now,
            updated_at=now
        )
        db.add(registry)
        
        # 4. Resolve logo / platform settings
        logo_attachment = db.query(WizardAttachmentDB).filter_by(
            session_id=session_id,
            attachment_type="LOGO"
        ).first()
        
        logo_storage_id = logo_attachment.id if logo_attachment else None
        
        branding = PlatformBrandingDB(
            tenant_id=tenant_id,
            primary_color="#4F46E5",
            secondary_color="#06B6D4",
            theme_mode="dark",
            app_name=profile.display_name,
            logo_storage_id=logo_storage_id
        )
        db.add(branding)
        
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="allow_self_registration", value="true"))
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="enable_notifications", value="true"))

        created_kc_users = []
        
        # 5. Create Keycloak IAM accounts
        principal_config = db.query(PrincipalConfigDB).filter_by(session_id=session_id).first()
        if not principal_config:
            raise ValueError("Principal configuration not found.")
            
        kc_client = KeycloakAdminClient()
        try:
            import asyncio
            kc_user_id = asyncio.run(kc_client.create_user(
                email=principal_config.email,
                name=principal_config.name,
                phone=principal_config.phone,
                password=principal_config.password,
                tenant_id=tenant_id
            ))
            asyncio.run(kc_client.assign_role(kc_user_id, "admin"))
            asyncio.run(kc_client.assign_role(kc_user_id, "Principal"))
            created_kc_users.append(kc_user_id)
        except Exception as e:
            logger.error(f"Failed to create Keycloak principal account: {e}")
            if os.getenv("TESTING") != "1":
                raise e
        finally:
            try:
                import asyncio
                asyncio.run(kc_client.close())
            except Exception:
                pass

        # 6. Pre-generate and create teacher IAM accounts
        teachers_config = db.query(TeacherConfigDB).filter_by(session_id=session_id).all()
        for tc in teachers_config:
            try:
                kc_client = KeycloakAdminClient()
                kc_teacher_id = asyncio.run(kc_client.create_user(
                    email=tc.email,
                    name=f"{tc.first_name} {tc.last_name}",
                    phone="",
                    password=_generate_temp_password(),
                    tenant_id=tenant_id
                ))
                asyncio.run(kc_client.assign_role(kc_teacher_id, "Teacher"))
                created_kc_users.append(kc_teacher_id)
            except Exception as e:
                logger.error(f"Failed to create Keycloak teacher account: {e}")
                if os.getenv("TESTING") != "1":
                    cls._compensate_keycloak_users(created_kc_users)
                    raise e
            finally:
                try:
                    import asyncio
                    asyncio.run(kc_client.close())
                except Exception:
                    pass

        # 7. Pre-generate mapping UUIDs for academics, students, and finance to avoid race conditions
        year_map = {}
        years_config = db.query(AcademicYearConfigDB).filter_by(session_id=session_id).all()
        for yc in years_config:
            year_map[yc.id] = str(uuid.uuid4())
            
        campus_map = {}
        campuses_config = db.query(CampusConfigDB).filter_by(session_id=session_id).all()
        for cc in campuses_config:
            campus_map[cc.id] = str(uuid.uuid4())
            
        class_map = {}
        section_map = {}
        classes_config = db.query(ClassConfigDB).filter_by(session_id=session_id).all()
        for cc in classes_config:
            class_map[cc.id] = str(uuid.uuid4())
            sections_config = db.query(SectionConfigDB).filter_by(class_config_id=cc.id).all()
            for sc in sections_config:
                section_map[(cc.name, sc.name)] = str(uuid.uuid4())
                
        student_id_map = {}
        students_config = db.query(StudentConfigDB).filter_by(session_id=session_id).all()
        for sc in students_config:
            student_id_map[sc.id] = str(uuid.uuid4())
            
        cat_map = {}
        cats_config = db.query(FeeCategoryConfigDB).filter_by(session_id=session_id).all()
        for cc in cats_config:
            cat_map[cc.id] = str(uuid.uuid4())
            
        plan_map = {}
        plans_config = db.query(FeePlanConfigDB).filter_by(session_id=session_id).all()
        for pc in plans_config:
            plan_map[pc.id] = str(uuid.uuid4())

        # 8. Serialize Academics configuration data
        academics_data = {
            "years": [
                {
                    "id": yc.id,
                    "target_id": year_map[yc.id],
                    "name": yc.name,
                    "start_date": yc.start_date.isoformat(),
                    "end_date": yc.end_date.isoformat()
                } for yc in years_config
            ],
            "terms": [],
            "campuses": [
                {
                    "id": cc.id,
                    "target_id": campus_map[cc.id],
                    "name": cc.name,
                    "address": cc.address,
                    "contact_info": cc.contact_info
                } for cc in campuses_config
            ],
            "classes": [
                {
                    "id": cc.id,
                    "target_id": class_map[cc.id],
                    "name": cc.name,
                    "campus_id": campus_map.get(cc.campus_config_id) or (list(campus_map.values())[0] if campus_map else "default"),
                    "sections": [
                        {
                            "target_id": section_map[(cc.name, sc.name)],
                            "name": sc.name,
                            "capacity": sc.capacity
                        } for sc in db.query(SectionConfigDB).filter_by(class_config_id=cc.id).all()
                    ]
                } for cc in classes_config
            ],
            "subjects": [
                {
                    "target_id": str(uuid.uuid4()),
                    "name": sc.name,
                    "code": sc.code,
                    "description": sc.description
                } for sc in db.query(SubjectConfigDB).filter_by(session_id=session_id).all()
            ]
        }
        
        for yc in years_config:
            terms_config = db.query(AcademicTermConfigDB).filter_by(academic_year_config_id=yc.id).all()
            for tc in terms_config:
                academics_data["terms"].append({
                    "target_id": str(uuid.uuid4()),
                    "name": tc.name,
                    "academic_year_id": year_map[yc.id],
                    "start_date": tc.start_date.isoformat(),
                    "end_date": tc.end_date.isoformat()
                })

        # 9. Serialize Students configuration data
        students_data = {
            "students": [
                {
                    "id": sc.id,
                    "target_id": student_id_map[sc.id],
                    "first_name": sc.first_name,
                    "last_name": sc.last_name,
                    "gender": sc.gender,
                    "admission_number": sc.admission_number,
                    "roll_number": sc.roll_number,
                    "section_id": section_map.get((sc.class_name, sc.section_name))
                } for sc in students_config
            ],
            "parents": [
                {
                    "student_config_id": pc.student_config_id,
                    "first_name": pc.first_name,
                    "last_name": pc.last_name,
                    "relationship_type": pc.relationship_type,
                    "phone": pc.phone,
                    "email": pc.email,
                    "is_primary": pc.is_primary
                } for pc in db.query(ParentConfigDB).filter_by(session_id=session_id).all()
            ]
        }

        # 10. Serialize Finance configuration data
        finance_data = {
            "categories": [
                {
                    "id": cc.id,
                    "target_id": cat_map[cc.id],
                    "name": cc.name,
                    "description": cc.description
                } for cc in cats_config
            ],
            "plans": []
        }
        
        for pc in plans_config:
            items_config = db.query(FeePlanItemConfigDB).filter_by(fee_plan_config_id=pc.id).all()
            items_list = [
                {
                    "target_id": str(uuid.uuid4()),
                    "fee_category_id": cat_map.get(ic.fee_category_config_id) or (list(cat_map.values())[0] if cat_map else "default"),
                    "amount": float(ic.amount),
                    "due_date": ic.due_date.isoformat()
                } for ic in items_config
            ]
            finance_data["plans"].append({
                "id": pc.id,
                "target_id": plan_map[pc.id],
                "name": pc.name,
                "description": pc.description,
                "items": items_list
            })

        # 11. Transaction Boundary: mark completed, save outbox, and commit db session
        try:
            session.status = "COMPLETED"
            session.completed_at = now
            session.locked_by_user_id = None
            session.lock_heartbeat_at = None
            session.active_editor = None
            
            analytics = OnboardingAnalyticsDB(
                session_id=session_id,
                event_name="WIZARD_COMPLETED",
                step_number=10,
                event_metadata={"tenant_id": tenant_id, "slug": tenant_slug}
            )
            db.add(analytics)
            
            event_id = str(uuid.uuid4())
            payload = {
                "tenant_id": tenant_id,
                "school_name": profile.display_name,
                "slug": tenant_slug,
                "occurred_at": now.isoformat(),
                "academics_data": academics_data,
                "students_data": students_data,
                "finance_data": finance_data
            }
            
            metadata_dict = {
                "event_id": event_id,
                "correlation_id": str(uuid.uuid4()),
                "causation_id": None,
                "aggregate_id": tenant_id,
                "tenant_id": tenant_id,
                "organization_id": None,
                "occurred_at": now.isoformat(),
                "version": "v1",
                "event_version": "v1",
                "schema_version": "1.0.0",
                "producer": "onboarding_service",
                "owner": "onboarding_team",
                "consumers": ["academics_team", "finance_team", "communication_team"],
                "schema_location": "schemas/onboarding/tenant_provisioned_v1.json"
            }
            
            outbox_payload = {
                "topic": "onboarding.provisioning",
                "event_type": "TenantProvisioned",
                "metadata": metadata_dict,
                "payload": payload
            }
            
            msg = OutboxMessage(
                id=event_id,
                topic="onboarding.provisioning",
                event_type="TenantProvisioned",
                payload=outbox_payload
            )
            db.add(msg)
            db.commit()
            return tenant_id
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to commit database transaction during finish_onboarding. Cleaning up Keycloak accounts: {e}")
            cls._compensate_keycloak_users(created_kc_users)
            raise e

    @classmethod
    def _compensate_keycloak_users(cls, user_ids: list[str]):
        if not user_ids:
            return
        kc_client = KeycloakAdminClient()
        try:
            import asyncio
            for uid in user_ids:
                try:
                    asyncio.run(kc_client.delete_user(uid))
                    logger.info(f"Compensated Keycloak user account: {uid}")
                except Exception as ex:
                    logger.error(f"Failed Keycloak account compensation for {uid}: {ex}")
        finally:
            try:
                import asyncio
                asyncio.run(kc_client.close())
            except Exception:
                pass
