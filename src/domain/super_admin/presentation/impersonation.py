from sqlalchemy.orm import Session
from datetime import datetime, timedelta, UTC
import logging

from src.domain.super_admin.infrastructure.models import ImpersonationSessionDB
from src.shared.events.audit import AuditLog

logger = logging.getLogger(__name__)

class ImpersonationError(Exception):
    pass

class ImpersonationManager:
    IDLE_TIMEOUT_MINUTES = 15

    @classmethod
    def start_session(
        cls,
        db: Session,
        admin_user_id: str,
        target_tenant_id: str,
        reason: str,
        ip: str,
        ua: str,
        fingerprint: str,
        duration_minutes: int = 60
    ) -> ImpersonationSessionDB:
        """
        Start secure impersonation session.
        Enforces one active session per administrator and registers metadata context.
        """
        now = datetime.now(UTC).replace(tzinfo=None)

        # 1. Enforce one active session per administrator
        cls.revoke_all_sessions(db, admin_user_id)

        # 2. Create session record
        session = ImpersonationSessionDB(
            admin_user_id=admin_user_id,
            target_tenant_id=target_tenant_id,
            reason=reason,
            ip_address=ip,
            user_agent=ua,
            device_fingerprint=fingerprint,
            read_only_mode=True, # Default to read-only for safety
            is_revoked=False,
            created_at=now,
            expires_at=now + timedelta(minutes=duration_minutes),
            last_activity_at=now
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        # 3. Log standardized audit event
        audit = AuditLog(
            tenant_id=target_tenant_id,
            user_id=admin_user_id,
            entity_name="ImpersonationSessionDB",
            entity_id=session.id,
            action="START_IMPERSONATION",
            changes=f"Impersonated tenant {target_tenant_id}. Reason: {reason}. IP: {ip}. UA: {ua}. Fingerprint: {fingerprint}"
        )
        db.add(audit)
        db.commit()

        return session

    @classmethod
    def validate_session(cls, db: Session, session_id: str) -> bool:
        """
        Validate session absolute timeout, idle timeout, and revocation status.
        Updates last activity time if valid.
        """
        now = datetime.now(UTC).replace(tzinfo=None)
        sess = db.query(ImpersonationSessionDB).filter_by(id=session_id).first()
        
        if not sess or sess.is_revoked:
            return False

        # Check absolute timeout
        if sess.expires_at < now:
            logger.info(f"[IMPERSONATION] Session {session_id} expired (Absolute timeout reached).")
            sess.is_revoked = True
            db.commit()
            return False

        # Check idle timeout
        idle_limit = sess.last_activity_at + timedelta(minutes=cls.IDLE_TIMEOUT_MINUTES)
        if idle_limit < now:
            logger.info(f"[IMPERSONATION] Session {session_id} expired (Idle timeout reached).")
            sess.is_revoked = True
            db.commit()
            return False

        # Update last activity
        sess.last_activity_at = now
        db.commit()
        return True

    @classmethod
    def revoke_session(cls, db: Session, session_id: str) -> None:
        """Revoke a specific impersonation session."""
        sess = db.query(ImpersonationSessionDB).filter_by(id=session_id).first()
        if sess and not sess.is_revoked:
            sess.is_revoked = True
            db.commit()
            logger.info(f"[IMPERSONATION] Revoked session {session_id}.")

    @classmethod
    def revoke_all_sessions(cls, db: Session, admin_user_id: str) -> None:
        """Revoke all active impersonation sessions for a specific administrator (Revoke-all operation)."""
        active_sessions = db.query(ImpersonationSessionDB).filter_by(
            admin_user_id=admin_user_id,
            is_revoked=False
        ).all()
        
        for sess in active_sessions:
            sess.is_revoked = True
            
        if active_sessions:
            db.commit()
            logger.info(f"[IMPERSONATION] Revoked all ({len(active_sessions)}) active sessions for admin {admin_user_id}.")
