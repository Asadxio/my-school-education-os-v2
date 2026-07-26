from typing import List, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from src.domain.lms.infrastructure.models import (
    CourseworkModel, AssignmentRubricModel, RubricCriterionModel,
    SubmissionModel, SubmissionVersionModel, SubmissionCriterionScoreModel,
    SubmissionAttachmentModel, TeacherFeedbackModel, ResubmissionPolicyModel,
    LMSParentVisibilityConfigModel, LearningAnalyticsModel, LMSAuditModel,
)
from src.shared.domain.enums import (
    CourseworkStatus, SubmissionStatus, GradebookSyncStatus, AcademicRiskLevel,
)


class CourseworkRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, coursework: CourseworkModel) -> CourseworkModel:
        self.db.add(coursework)
        self.db.commit()
        return coursework

    def get_by_id(self, coursework_id: str, tenant_id: str) -> Optional[CourseworkModel]:
        return (
            self.db.query(CourseworkModel)
            .filter(CourseworkModel.id == coursework_id,
                    CourseworkModel.tenant_id == tenant_id,
                    CourseworkModel.deleted_at.is_(None))
            .first()
        )

    def list_coursework(
        self, tenant_id: str, campus_id: str,
        class_id: Optional[str] = None,
        section_id: Optional[str] = None,
        subject_id: Optional[str] = None,
        status: Optional[CourseworkStatus] = None,
    ) -> List[CourseworkModel]:
        q = self.db.query(CourseworkModel).filter(
            CourseworkModel.tenant_id == tenant_id,
            CourseworkModel.campus_id == campus_id,
            CourseworkModel.deleted_at.is_(None),
        )
        if class_id:
            q = q.filter(CourseworkModel.class_id == class_id)
        if section_id:
            q = q.filter(CourseworkModel.section_id == section_id)
        if subject_id:
            q = q.filter(CourseworkModel.subject_id == subject_id)
        if status:
            q = q.filter(CourseworkModel.status == status)
        return q.order_by(CourseworkModel.due_date.asc()).all()


class RubricRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_rubric(self, rubric: AssignmentRubricModel) -> AssignmentRubricModel:
        self.db.add(rubric)
        self.db.commit()
        return rubric

    def save_criterion(self, criterion: RubricCriterionModel) -> RubricCriterionModel:
        self.db.add(criterion)
        self.db.commit()
        return criterion

    def get_rubric_by_id(self, rubric_id: str, tenant_id: str) -> Optional[AssignmentRubricModel]:
        return (
            self.db.query(AssignmentRubricModel)
            .filter(AssignmentRubricModel.id == rubric_id,
                    AssignmentRubricModel.tenant_id == tenant_id,
                    AssignmentRubricModel.deleted_at.is_(None))
            .first()
        )


class SubmissionRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_submission(self, sub: SubmissionModel) -> SubmissionModel:
        self.db.add(sub)
        self.db.commit()
        return sub

    def save_version(self, version: SubmissionVersionModel) -> SubmissionVersionModel:
        self.db.add(version)
        self.db.commit()
        return version

    def save_criterion_score(self, score: SubmissionCriterionScoreModel) -> SubmissionCriterionScoreModel:
        self.db.add(score)
        self.db.commit()
        return score

    def save_attachment(self, att: SubmissionAttachmentModel) -> SubmissionAttachmentModel:
        self.db.add(att)
        self.db.commit()
        return att

    def get_submission_by_id(self, submission_id: str, tenant_id: str) -> Optional[SubmissionModel]:
        return (
            self.db.query(SubmissionModel)
            .filter(SubmissionModel.id == submission_id,
                    SubmissionModel.tenant_id == tenant_id,
                    SubmissionModel.deleted_at.is_(None))
            .first()
        )

    def get_student_submission(self, coursework_id: str, student_id: str, tenant_id: str) -> Optional[SubmissionModel]:
        return (
            self.db.query(SubmissionModel)
            .filter(SubmissionModel.coursework_id == coursework_id,
                    SubmissionModel.student_id == student_id,
                    SubmissionModel.tenant_id == tenant_id,
                    SubmissionModel.deleted_at.is_(None))
            .first()
        )

    def list_by_coursework(self, coursework_id: str, tenant_id: str) -> List[SubmissionModel]:
        return (
            self.db.query(SubmissionModel)
            .filter(SubmissionModel.coursework_id == coursework_id,
                    SubmissionModel.tenant_id == tenant_id,
                    SubmissionModel.deleted_at.is_(None))
            .all()
        )

    def list_by_student(self, student_id: str, tenant_id: str) -> List[SubmissionModel]:
        return (
            self.db.query(SubmissionModel)
            .filter(SubmissionModel.student_id == student_id,
                    SubmissionModel.tenant_id == tenant_id,
                    SubmissionModel.deleted_at.is_(None))
            .order_by(SubmissionModel.submitted_at.desc())
            .all()
        )


class FeedbackAndPolicyRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_feedback(self, feedback: TeacherFeedbackModel) -> TeacherFeedbackModel:
        self.db.add(feedback)
        self.db.commit()
        return feedback

    def save_policy(self, policy: ResubmissionPolicyModel) -> ResubmissionPolicyModel:
        self.db.add(policy)
        self.db.commit()
        return policy

    def get_policy(self, coursework_id: str, tenant_id: str) -> Optional[ResubmissionPolicyModel]:
        return (
            self.db.query(ResubmissionPolicyModel)
            .filter(ResubmissionPolicyModel.coursework_id == coursework_id,
                    ResubmissionPolicyModel.tenant_id == tenant_id,
                    ResubmissionPolicyModel.deleted_at.is_(None))
            .first()
        )

    def get_visibility_config(self, tenant_id: str) -> Optional[LMSParentVisibilityConfigModel]:
        return (
            self.db.query(LMSParentVisibilityConfigModel)
            .filter(LMSParentVisibilityConfigModel.tenant_id == tenant_id,
                    LMSParentVisibilityConfigModel.deleted_at.is_(None))
            .first()
        )

    def save_visibility_config(self, config: LMSParentVisibilityConfigModel) -> LMSParentVisibilityConfigModel:
        self.db.add(config)
        self.db.commit()
        return config


class AnalyticsRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_analytics(self, analytics: LearningAnalyticsModel) -> LearningAnalyticsModel:
        self.db.add(analytics)
        self.db.commit()
        return analytics

    def get_student_analytics(self, student_id: str, tenant_id: str) -> List[LearningAnalyticsModel]:
        return (
            self.db.query(LearningAnalyticsModel)
            .filter(LearningAnalyticsModel.student_id == student_id,
                    LearningAnalyticsModel.tenant_id == tenant_id,
                    LearningAnalyticsModel.deleted_at.is_(None))
            .all()
        )


class LMSAuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def log_audit(self, audit: LMSAuditModel) -> LMSAuditModel:
        self.db.add(audit)
        self.db.commit()
        return audit
