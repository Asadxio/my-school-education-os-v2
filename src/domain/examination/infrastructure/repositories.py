from typing import List, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_

from src.domain.examination.infrastructure.models import (
    ExamSessionModel,
    AssessmentTemplateModel,
    AssessmentComponentModel,
    SubjectExamModel,
    MarksEntryModel,
    MarksAuditModel,
    GradeBoundaryModel,
    StudentResultModel,
    ResultPublicationApprovalModel,
    PromotionRuleModel, ReportCardModel,
    ModerationRequestModel,
    TranscriptModel,
    ExamModerationRequestModel,
    GpaAuditModel,
)
from src.shared.domain.enums import (
    ExamSessionStatus, MarksEntryStatus,
    ModerationDecision, ResultApprovalStatus,
)


class ExamSessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, session: ExamSessionModel) -> ExamSessionModel:
        self.db.add(session)
        self.db.commit()
        return session

    def get_by_id(self, session_id: str, tenant_id: str) -> Optional[ExamSessionModel]:
        return (
            self.db.query(ExamSessionModel)
            .filter(ExamSessionModel.id == session_id,
                    ExamSessionModel.tenant_id == tenant_id,
                    ExamSessionModel.deleted_at.is_(None))
            .first()
        )

    def list_by_campus(self, tenant_id: str, campus_id: str,
                        academic_year: Optional[str] = None,
                        term: Optional[str] = None) -> List[ExamSessionModel]:
        q = self.db.query(ExamSessionModel).filter(
            ExamSessionModel.tenant_id == tenant_id,
            ExamSessionModel.campus_id == campus_id,
            ExamSessionModel.deleted_at.is_(None),
        )
        if academic_year:
            q = q.filter(ExamSessionModel.academic_year == academic_year)
        if term:
            q = q.filter(ExamSessionModel.term == term)
        return q.order_by(ExamSessionModel.start_date).all()


class AssessmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_template(self, template: AssessmentTemplateModel) -> AssessmentTemplateModel:
        self.db.add(template)
        self.db.commit()
        return template

    def get_template_by_id(self, template_id: str, tenant_id: str) -> Optional[AssessmentTemplateModel]:
        return (
            self.db.query(AssessmentTemplateModel)
            .options(joinedload(AssessmentTemplateModel.components))
            .filter(AssessmentTemplateModel.id == template_id,
                    AssessmentTemplateModel.tenant_id == tenant_id,
                    AssessmentTemplateModel.deleted_at.is_(None))
            .first()
        )

    def list_templates(self, tenant_id: str) -> List[AssessmentTemplateModel]:
        return (
            self.db.query(AssessmentTemplateModel)
            .options(joinedload(AssessmentTemplateModel.components))
            .filter(AssessmentTemplateModel.tenant_id == tenant_id,
                    AssessmentTemplateModel.deleted_at.is_(None))
            .all()
        )

    def save_subject_exam(self, subject_exam: SubjectExamModel) -> SubjectExamModel:
        self.db.add(subject_exam)
        self.db.commit()
        return subject_exam

    def get_subject_exam_by_id(self, subject_exam_id: str, tenant_id: str) -> Optional[SubjectExamModel]:
        return (
            self.db.query(SubjectExamModel)
            .filter(SubjectExamModel.id == subject_exam_id,
                    SubjectExamModel.tenant_id == tenant_id,
                    SubjectExamModel.deleted_at.is_(None))
            .first()
        )

    def list_subject_exams(self, exam_session_id: str, tenant_id: str,
                            section_id: Optional[str] = None) -> List[SubjectExamModel]:
        q = self.db.query(SubjectExamModel).filter(
            SubjectExamModel.exam_session_id == exam_session_id,
            SubjectExamModel.tenant_id == tenant_id,
            SubjectExamModel.deleted_at.is_(None),
        )
        if section_id:
            q = q.filter(SubjectExamModel.section_id == section_id)
        return q.all()


class MarksRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_entry(self, entry: MarksEntryModel) -> MarksEntryModel:
        self.db.add(entry)
        self.db.commit()
        return entry

    def save_audit(self, audit: MarksAuditModel) -> MarksAuditModel:
        self.db.add(audit)
        self.db.commit()
        return audit

    def get_entry(self, subject_exam_id: str, student_id: str,
                   tenant_id: str) -> Optional[MarksEntryModel]:
        return (
            self.db.query(MarksEntryModel)
            .filter(MarksEntryModel.subject_exam_id == subject_exam_id,
                    MarksEntryModel.student_id == student_id,
                    MarksEntryModel.tenant_id == tenant_id,
                    MarksEntryModel.deleted_at.is_(None))
            .first()
        )

    def get_entry_by_id(self, entry_id: str, tenant_id: str) -> Optional[MarksEntryModel]:
        return (
            self.db.query(MarksEntryModel)
            .filter(MarksEntryModel.id == entry_id,
                    MarksEntryModel.tenant_id == tenant_id,
                    MarksEntryModel.deleted_at.is_(None))
            .first()
        )

    def list_by_subject_exam(self, subject_exam_id: str,
                              tenant_id: str) -> List[MarksEntryModel]:
        return (
            self.db.query(MarksEntryModel)
            .filter(MarksEntryModel.subject_exam_id == subject_exam_id,
                    MarksEntryModel.tenant_id == tenant_id,
                    MarksEntryModel.deleted_at.is_(None))
            .all()
        )

    def list_by_student_session(self, student_id: str, exam_session_id: str,
                                  tenant_id: str) -> List[MarksEntryModel]:
        return (
            self.db.query(MarksEntryModel)
            .filter(MarksEntryModel.student_id == student_id,
                    MarksEntryModel.exam_session_id == exam_session_id,
                    MarksEntryModel.tenant_id == tenant_id,
                    MarksEntryModel.deleted_at.is_(None))
            .all()
        )

    def save_moderation(self, req: ModerationRequestModel) -> ModerationRequestModel:
        self.db.add(req)
        self.db.commit()
        return req

    def get_moderation_by_id(self, req_id: str, tenant_id: str) -> Optional[ModerationRequestModel]:
        return (
            self.db.query(ModerationRequestModel)
            .filter(ModerationRequestModel.id == req_id,
                    ModerationRequestModel.tenant_id == tenant_id,
                    ModerationRequestModel.deleted_at.is_(None))
            .first()
        )


class GradeRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_boundary(self, boundary: GradeBoundaryModel) -> GradeBoundaryModel:
        self.db.add(boundary)
        self.db.commit()
        return boundary

    def get_active_scale(self, grade_scale_id: str, tenant_id: str,
                          as_of_date: Optional[date] = None) -> List[GradeBoundaryModel]:
        """Return the active grade boundaries for a scale as of a given date."""
        ref = as_of_date or date.today()
        q = self.db.query(GradeBoundaryModel).filter(
            GradeBoundaryModel.grade_scale_id == grade_scale_id,
            GradeBoundaryModel.tenant_id == tenant_id,
            GradeBoundaryModel.effective_from <= ref,
            GradeBoundaryModel.deleted_at.is_(None),
        ).filter(
            (GradeBoundaryModel.effective_to.is_(None)) |
            (GradeBoundaryModel.effective_to >= ref)
        )
        return q.order_by(GradeBoundaryModel.min_percentage.desc()).all()

    def list_scales(self, tenant_id: str) -> List[GradeBoundaryModel]:
        return (
            self.db.query(GradeBoundaryModel)
            .filter(GradeBoundaryModel.tenant_id == tenant_id,
                    GradeBoundaryModel.deleted_at.is_(None))
            .order_by(GradeBoundaryModel.grade_scale_id,
                      GradeBoundaryModel.min_percentage.desc())
            .all()
        )

    def get_promotion_rule(self, tenant_id: str, academic_year: str,
                            from_class_id: str) -> Optional[PromotionRuleModel]:
        return (
            self.db.query(PromotionRuleModel)
            .filter(PromotionRuleModel.tenant_id == tenant_id,
                    PromotionRuleModel.academic_year == academic_year,
                    PromotionRuleModel.from_class_id == from_class_id,
                    PromotionRuleModel.deleted_at.is_(None))
            .first()
        )

    def save_promotion_rule(self, rule: PromotionRuleModel) -> PromotionRuleModel:
        self.db.add(rule)
        self.db.commit()
        return rule


class ResultRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_result(self, result: StudentResultModel) -> StudentResultModel:
        self.db.add(result)
        self.db.commit()
        return result

    def get_result(self, exam_session_id: str, student_id: str,
                    tenant_id: str) -> Optional[StudentResultModel]:
        return (
            self.db.query(StudentResultModel)
            .filter(StudentResultModel.exam_session_id == exam_session_id,
                    StudentResultModel.student_id == student_id,
                    StudentResultModel.tenant_id == tenant_id,
                    StudentResultModel.deleted_at.is_(None))
            .first()
        )

    def list_section_results(self, exam_session_id: str, section_id: str,
                               tenant_id: str) -> List[StudentResultModel]:
        return (
            self.db.query(StudentResultModel)
            .filter(StudentResultModel.exam_session_id == exam_session_id,
                    StudentResultModel.section_id == section_id,
                    StudentResultModel.tenant_id == tenant_id,
                    StudentResultModel.deleted_at.is_(None))
            .all()
        )

    def list_session_results(self, exam_session_id: str,
                               tenant_id: str) -> List[StudentResultModel]:
        return (
            self.db.query(StudentResultModel)
            .filter(StudentResultModel.exam_session_id == exam_session_id,
                    StudentResultModel.tenant_id == tenant_id,
                    StudentResultModel.deleted_at.is_(None))
            .all()
        )

    def save_approval(self, approval: ResultPublicationApprovalModel) -> ResultPublicationApprovalModel:
        self.db.add(approval)
        self.db.commit()
        return approval

    def get_approval(self, exam_session_id: str, section_id: str,
                      tenant_id: str) -> Optional[ResultPublicationApprovalModel]:
        return (
            self.db.query(ResultPublicationApprovalModel)
            .filter(ResultPublicationApprovalModel.exam_session_id == exam_session_id,
                    ResultPublicationApprovalModel.section_id == section_id,
                    ResultPublicationApprovalModel.tenant_id == tenant_id,
                    ResultPublicationApprovalModel.deleted_at.is_(None))
            .first()
        )

    def save_report_card(self, card: ReportCardModel) -> ReportCardModel:
        self.db.add(card)
        self.db.commit()
        return card

    def get_report_card(self, exam_session_id: str, student_id: str,
                         tenant_id: str) -> Optional[ReportCardModel]:
        return (
            self.db.query(ReportCardModel)
            .filter(ReportCardModel.exam_session_id == exam_session_id,
                    ReportCardModel.student_id == student_id,
                    ReportCardModel.tenant_id == tenant_id,
                    ReportCardModel.deleted_at.is_(None))
            .order_by(ReportCardModel.version.desc())
            .first()
        )

    def list_student_report_cards(self, student_id: str,
                                   tenant_id: str) -> List[ReportCardModel]:
        return (
            self.db.query(ReportCardModel)
            .filter(ReportCardModel.student_id == student_id,
                    ReportCardModel.tenant_id == tenant_id,
                    ReportCardModel.deleted_at.is_(None))
            .order_by(ReportCardModel.generated_at.desc())
            .all()
        )

    def save_transcript(self, transcript: TranscriptModel) -> TranscriptModel:
        self.db.add(transcript)
        self.db.commit()
        return transcript

    def get_transcript(self, student_id: str, academic_year: str,
                        tenant_id: str) -> Optional[TranscriptModel]:
        return (
            self.db.query(TranscriptModel)
            .filter(TranscriptModel.student_id == student_id,
                    TranscriptModel.academic_year == academic_year,
                    TranscriptModel.tenant_id == tenant_id,
                    TranscriptModel.deleted_at.is_(None))
            .order_by(TranscriptModel.generated_at.desc())
            .first()
        )

    def list_student_transcripts(self, student_id: str,
                                   tenant_id: str) -> List[TranscriptModel]:
        return (
            self.db.query(TranscriptModel)
            .filter(TranscriptModel.student_id == student_id,
                    TranscriptModel.tenant_id == tenant_id,
                    TranscriptModel.deleted_at.is_(None))
            .order_by(TranscriptModel.generated_at.desc())
            .all()
        )


class ExamModerationRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, request: ExamModerationRequestModel) -> ExamModerationRequestModel:
        self.db.add(request)
        self.db.commit()
        return request

    def get_by_session(self, exam_session_id: str, tenant_id: str) -> Optional[ExamModerationRequestModel]:
        return (
            self.db.query(ExamModerationRequestModel)
            .filter(
                ExamModerationRequestModel.exam_session_id == exam_session_id,
                ExamModerationRequestModel.tenant_id == tenant_id,
                ExamModerationRequestModel.deleted_at.is_(None)
            )
            .first()
        )


class GpaAuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, audit: GpaAuditModel) -> GpaAuditModel:
        self.db.add(audit)
        self.db.commit()
        return audit

    def list_student_history(self, student_id: str, tenant_id: str) -> List[GpaAuditModel]:
        return (
            self.db.query(GpaAuditModel)
            .filter(
                GpaAuditModel.student_id == student_id,
                GpaAuditModel.tenant_id == tenant_id,
                GpaAuditModel.deleted_at.is_(None)
            )
            .order_by(GpaAuditModel.timestamp.desc())
            .all()
        )
