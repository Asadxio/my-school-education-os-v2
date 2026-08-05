import hashlib
import uuid
from datetime import datetime, UTC
from sqlalchemy.orm import Session
from src.domain.auth.infrastructure.models import PlatformAuditLogDB

class AuditService:
    @classmethod
    def log_action(
        cls,
        db: Session,
        tenant_id: str,
        actor_id: str,
        actor_type: str,
        entity_type: str,
        entity_id: str,
        action: str,
        state_before: dict = None,
        state_after: dict = None,
        correlation_id: str = None,
        request_id: str = None,
        request_method: str = "GET",
        endpoint: str = "",
        response_status: int = 200,
        latency_ms: int = 0
    ) -> PlatformAuditLogDB:
        # 1. Fetch the last log block to get previous_hash
        last_log = db.query(PlatformAuditLogDB).filter_by(tenant_id=tenant_id).order_by(PlatformAuditLogDB.created_at.desc()).first()
        prev_hash = last_log.current_hash if last_log else "0" * 64

        now = datetime.utcnow()
        corr_id = correlation_id or str(uuid.uuid4())
        req_id = request_id or str(uuid.uuid4())

        # 2. Compute checksum hash block
        payload = f"{prev_hash}|{actor_id}|{action}|{entity_type}|{entity_id}|{now.isoformat()}"
        h = hashlib.sha256()
        h.update(payload.encode("utf-8"))
        curr_hash = h.hexdigest()

        log = PlatformAuditLogDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            actor_id=actor_id,
            actor_type=actor_type,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            state_before=state_before,
            state_after=state_after,
            previous_hash=prev_hash,
            current_hash=curr_hash,
            correlation_id=corr_id,
            request_id=req_id,
            request_method=request_method,
            endpoint=endpoint,
            response_status=response_status,
            latency_ms=latency_ms,
            created_at=now
        )
        db.add(log)
        db.commit()
        return log

    @classmethod
    def verify_audit_chain(cls, db: Session, tenant_id: str) -> bool:
        """
        Walks through the entire chain of audit logs from beginning to end
        and verifies the validity of the SHA-256 hashes.
        """
        logs = db.query(PlatformAuditLogDB).filter_by(tenant_id=tenant_id).order_by(PlatformAuditLogDB.created_at.asc()).all()
        expected_prev = "0" * 64

        for log in logs:
            if log.previous_hash != expected_prev:
                return False

            payload = f"{log.previous_hash}|{log.actor_id}|{log.action}|{log.entity_type}|{log.entity_id}|{log.created_at.isoformat()}"
            h = hashlib.sha256()
            h.update(payload.encode("utf-8"))
            if log.current_hash != h.hexdigest():
                return False

            expected_prev = log.current_hash

        return True
