import logging
import time
import os
import uuid
import traceback
from datetime import datetime, UTC, timedelta
from src.shared.utils.datetime import utc_now_naive
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.domain.super_admin.infrastructure.models import BackgroundJobDB
from src.domain.onboarding.application.provisioner import TenantProvisionerSaga

logger = logging.getLogger(__name__)

class BackgroundWorker:
    def __init__(self):
        self.worker_id = f"worker-{str(uuid.uuid4())[:8]}"

    def process_pending_jobs(self):
        from src.shared.auth.tenant import TenantContext, UserContext
        db = SessionLocal()
        try:
            # Look for jobs that are PENDING or ready for retry
            now = utc_now_naive()
            # IMPORTANT: Use execution_options to bypass the global ORM tenant filter.
            # The worker is a cross-tenant background process — TenantContext is not
            # set in this thread, so we must bypass the row-level filter explicitly.
            job = db.query(BackgroundJobDB).execution_options(include_deleted=True).filter(
                BackgroundJobDB.status.in_(["PENDING", "FAILED"]),
                BackgroundJobDB.retry_count < BackgroundJobDB.max_retries,
                (BackgroundJobDB.next_retry_at == None) | (BackgroundJobDB.next_retry_at <= now)
            ).first()

            if not job:
                return False

            # Set TenantContext from the job's tenant before processing.
            # This is required so that all ORM queries within job execution
            # are correctly scoped to the right tenant.
            job_tenant_id = job.tenant_id or "system"
            TenantContext.set_tenant_id(job_tenant_id)
            UserContext.set_user_id("system-worker")

            # Lock the job for processing
            job.status = "RUNNING"
            job.worker_id = self.worker_id
            job.updated_at = utc_now_naive()
            db.commit()
            
            logger.info(f"Worker {self.worker_id} acquired job {job.id} of type {job.job_type}")
            
            start_time = time.perf_counter()
            try:
                if job.job_type == "School Provision":
                    onboarding_request_id = job.payload.get("onboarding_request_id")
                    if not onboarding_request_id:
                        raise ValueError("Missing onboarding_request_id in job payload")

                    # Run Provisioner Saga
                    saga = TenantProvisionerSaga(db, onboarding_request_id)
                    tenant_id = saga.execute()
                    
                    job.tenant_id = tenant_id
                    job.status = "SUCCESS"
                    job.last_error = None
                elif job.job_type == "Bulk Import":
                    import_job_id = job.payload.get("import_job_id")
                    file_path = job.payload.get("file_path")
                    mime_type = job.payload.get("mime_type")
                    entity_type = job.payload.get("entity_type")
                    profile_name = job.payload.get("profile_name")
                    dry_run = job.payload.get("dry_run", True)

                    from src.domain.onboarding.application.import_service import BulkImportService
                    if dry_run:
                        BulkImportService.execute_dry_run(
                            db, job.tenant_id, import_job_id, file_path, mime_type, entity_type, profile_name
                        )
                    else:
                        BulkImportService.execute_commit_import(
                            db, job.tenant_id, import_job_id, file_path, mime_type, entity_type, profile_name
                        )
                    job.status = "SUCCESS"
                    job.last_error = None
                else:
                    raise NotImplementedError(f"Job type {job.job_type} is not implemented")
                
                execution_time = int((time.perf_counter() - start_time) * 1000)
                job.execution_time_ms = execution_time
                job.updated_at = utc_now_naive()
                db.commit()
                logger.info(f"Worker {self.worker_id} successfully completed job {job.id}")
                
            except Exception as e:
                db.rollback()
                execution_time = int((time.perf_counter() - start_time) * 1000)
                
                job.retry_count += 1
                job.last_error = str(e)
                job.execution_time_ms = execution_time
                job.updated_at = utc_now_naive()
                
                if job.retry_count >= job.max_retries:
                    job.status = "FAILED"
                    job.next_retry_at = None
                    logger.error(f"Worker {self.worker_id} failed job {job.id} permanently after {job.retry_count} retries. Error: {e}")
                else:
                    # Exponential backoff retry mapping
                    backoff_minutes = 2 ** job.retry_count
                    job.next_retry_at = utc_now_naive() + timedelta(minutes=backoff_minutes)
                    job.status = "PENDING"
                    logger.warning(f"Worker {self.worker_id} failed job {job.id}. Scheduled retry #{job.retry_count} in {backoff_minutes} mins. Error: {e}")
                
                db.commit()

            return True

        except Exception as global_err:
            logger.error(f"Global worker error: {global_err}\n{traceback.format_exc()}")
            return False
        finally:
            db.close()

    def run_loop(self, interval_seconds: float = 1.0, max_iterations: int = None):
        """Runs the worker loop continuously or up to a fixed number of iterations for testing."""
        iterations = 0
        logger.info(f"Worker {self.worker_id} starting job loop.")
        while max_iterations is None or iterations < max_iterations:
            processed = self.process_pending_jobs()
            if not processed:
                time.sleep(interval_seconds)
            if max_iterations is not None:
                iterations += 1
