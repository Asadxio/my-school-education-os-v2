import logging
import uuid
import time
from datetime import datetime, UTC, timedelta
from typing import Dict, Any, List, Callable
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.domain.super_admin.infrastructure.models import (
    TenantRegistryDB, TenantCustomDomainDB,
    ProvisionLogDB, BackgroundJobDB
)
from src.domain.billing.infrastructure.models import (
    TenantSubscriptionDB, SubscriptionPlanDB, PlanVersionDB, PlanPricingDB
)
from src.shared.events.outbox import OutboxMessage
from src.domain.onboarding.presentation.keycloak_client import KeycloakAdminClient
from src.domain.onboarding.infrastructure.models import OnboardingRequestDB, PlatformSettingDB, PlatformBrandingDB

logger = logging.getLogger(__name__)

class SagaStep:
    def __init__(self, name: str, state: str, action: Callable[[Session, Dict[str, Any]], Dict[str, Any]], compensate: Callable[[Session, Dict[str, Any]], None]):
        self.name = name
        self.state = state
        self.action = action
        self.compensate = compensate

class TenantProvisionerSaga:
    def __init__(self, db: Session, onboarding_request_id: str):
        self.db = db
        self.onboarding_request_id = onboarding_request_id
        self.context: Dict[str, Any] = {}
        self.steps: List[SagaStep] = []
        self._init_steps()

    def _init_steps(self):
        # Step 1: Create Tenant Registry & Platform Branding
        self.steps.append(SagaStep(
            name="Create Tenant Registry",
            state="TENANT_CREATED",
            action=self._action_create_tenant,
            compensate=self._compensate_create_tenant
        ))
        # Step 2: Provision Keycloak IAM Principal
        self.steps.append(SagaStep(
            name="Create IAM Account",
            state="IAM_CREATED",
            action=self._action_create_iam,
            compensate=self._compensate_create_iam
        ))
        # Step 3: Seed Default Campus Hierarchy Data
        self.steps.append(SagaStep(
            name="Seed Default Layout",
            state="DEFAULT_DATA",
            action=self._action_seed_data,
            compensate=self._compensate_seed_data
        ))
        # Step 4: Provision Trial Subscription
        self.steps.append(SagaStep(
            name="Provision Subscription",
            state="SUBSCRIPTION_CREATED",
            action=self._action_create_subscription,
            compensate=self._compensate_create_subscription
        ))

    # --- Actions ---
    def _action_create_tenant(self, db: Session, context: Dict[str, Any]) -> Dict[str, Any]:
        req = db.query(OnboardingRequestDB).filter_by(id=self.onboarding_request_id).first()
        if not req:
            raise ValueError("Onboarding request not found")

        tenant_slug = req.school_name.lower().replace(" ", "-")
        # Ensure unique slug
        existing = db.query(TenantRegistryDB).filter_by(slug=tenant_slug).first()
        if existing:
            tenant_slug = f"{tenant_slug}-{str(uuid.uuid4())[:6]}"

        tenant_id = str(uuid.uuid4())
        
        # Insert Tenant Registry
        registry = TenantRegistryDB(
            tenant_id=tenant_id,
            slug=tenant_slug,
            display_name=req.school_name,
            legal_name=req.school_name,
            status="TENANT_CREATED",
        )
        db.add(registry)

        # Insert Branding settings
        branding = PlatformBrandingDB(
            tenant_id=tenant_id,
            primary_color=(req.draft_data or {}).get("primary_color", "#4F46E5"),
            secondary_color=(req.draft_data or {}).get("secondary_color", "#06B6D4"),
            theme_mode="dark",
            app_name=req.school_name
        )
        db.add(branding)

        # Default platform settings
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="allow_self_registration", value="true"))
        db.add(PlatformSettingDB(tenant_id=tenant_id, key="enable_notifications", value="true"))

        # Save to context for downstream steps
        context["tenant_id"] = tenant_id
        context["tenant_slug"] = tenant_slug
        context["school_name"] = req.school_name
        context["principal_email"] = req.principal_email
        context["principal_name"] = req.principal_name
        context["principal_phone"] = req.principal_phone
        context["password"] = (req.draft_data or {}).get("principal_password", "TempPass123!")

        return context

    def _compensate_create_tenant(self, db: Session, context: Dict[str, Any]):
        tenant_id = context.get("tenant_id")
        if tenant_id:
            db.query(TenantRegistryDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).delete(synchronize_session=False)
            db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).delete(synchronize_session=False)
            db.query(PlatformSettingDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).delete(synchronize_session=False)

    def _action_create_iam(self, db: Session, context: Dict[str, Any]) -> Dict[str, Any]:
        kc_client = KeycloakAdminClient()
        try:
            # Generate Keycloak user mapping
            import asyncio
            kc_user_id = asyncio.run(kc_client.create_user(
                email=context["principal_email"],
                name=context["principal_name"],
                phone=context["principal_phone"],
                password=context["password"],
                tenant_id=context["tenant_id"]
            ))
            asyncio.run(kc_client.assign_role(kc_user_id, "admin"))
            asyncio.run(kc_client.assign_role(kc_user_id, "Principal"))
            context["keycloak_user_id"] = kc_user_id
        finally:
            asyncio.run(kc_client.close())
        return context

    def _compensate_create_iam(self, db: Session, context: Dict[str, Any]):
        kc_user_id = context.get("keycloak_user_id")
        if kc_user_id:
            kc_client = KeycloakAdminClient()
            import asyncio
            try:
                asyncio.run(kc_client.delete_user(kc_user_id))
            except Exception as e:
                logger.error(f"Failed Keycloak compensation: {e}")
            finally:
                asyncio.run(kc_client.close())

    def _action_seed_data(self, db: Session, context: Dict[str, Any]) -> Dict[str, Any]:
        # No-op action to satisfy state transition matrix without direct ORM imports
        return context

    def _compensate_seed_data(self, db: Session, context: Dict[str, Any]):
        # No-op compensation
        pass

    def _action_create_subscription(self, db: Session, context: Dict[str, Any]) -> Dict[str, Any]:
        tenant_id = context["tenant_id"]

        # Ensure a base plan exists, otherwise seed one
        plan = db.query(SubscriptionPlanDB).filter_by(code="TRIAL").first()
        if not plan:
            plan = SubscriptionPlanDB(
                name="Trial Plan",
                code="TRIAL",
                description="Default onboarding trial plan",
                is_active=True
            )
            db.add(plan)
            db.flush()

        # Ensure plan version exists
        version = db.query(PlanVersionDB).filter_by(plan_id=plan.id, is_current=True).first()
        if not version:
            version = PlanVersionDB(
                plan_id=plan.id,
                version_number=1,
                is_active=True,
                effective_from=datetime.now(UTC),
                is_current=True
            )
            db.add(version)
            db.flush()

        # Ensure plan pricing exists
        pricing = db.query(PlanPricingDB).filter_by(plan_version_id=version.id).first()
        if not pricing:
            pricing = PlanPricingDB(
                plan_version_id=version.id,
                currency="USD",
                region="Global",
                amount=0.00,
                billing_interval="month",
                is_seat_based=False
            )
            db.add(pricing)
            db.flush()

        # Provision Tenant Subscription
        now = datetime.now(UTC)
        sub = TenantSubscriptionDB(
            tenant_id=tenant_id,
            plan_version_id=version.id,
            pricing_id=pricing.id,
            status="TRIAL",
            trial_start_date=now,
            trial_end_date=now + timedelta(days=14),
            quantity=1,
            max_student_licenses=100,
            max_staff_licenses=15,
            max_storage_gb=10,
            max_api_calls_monthly=50000
        )
        db.add(sub)
        return context

    def _compensate_create_subscription(self, db: Session, context: Dict[str, Any]):
        tenant_id = context.get("tenant_id")
        if tenant_id:
            db.query(TenantSubscriptionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).delete(synchronize_session=False)

    # --- Run Saga ---
    def execute(self) -> str:
        executed_steps: List[SagaStep] = []
        
        # Start state logging
        req = self.db.query(OnboardingRequestDB).filter_by(id=self.onboarding_request_id).first()
        if not req:
            raise ValueError("Onboarding request not found")

        req.status = "REGISTERED"
        self.db.commit()

        try:
            for step in self.steps:
                start_time = time.perf_counter()
                
                # Update status
                req.status = step.state
                self.db.commit()

                # Execute action
                self.context = step.action(self.db, self.context)
                self.db.flush()
                
                execution_time = int((time.perf_counter() - start_time) * 1000)
                executed_steps.append(step)

                # Log step observability
                log = ProvisionLogDB(
                    tenant_id=self.context.get("tenant_id", "default"),
                    step_name=step.name,
                    status="SUCCESS",
                    execution_time_ms=execution_time
                )
                self.db.add(log)
                self.db.commit()

            # Finalize: Mark Tenant Registry as ACTIVE
            # Use include_deleted=True to bypass tenant-scoping (system-level operation)
            tenant_id = self.context["tenant_id"]
            registry = self.db.query(TenantRegistryDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
            if registry:
                registry.status = "ACTIVE"
            req.status = "COMPLETED"
            self.db.commit()

            # 5. Emit Outbox Events
            self._emit_outbox_events(tenant_id)
            self.db.commit()
            return tenant_id

        except Exception as e:
            logger.error(f"Saga execution failed: {e}. Initiating rollback...")
            self.db.rollback()

            # Execute rollbacks in reverse order
            for step in reversed(executed_steps):
                try:
                    step.compensate(self.db, self.context)
                    log = ProvisionLogDB(
                        tenant_id=self.context.get("tenant_id", "default"),
                        step_name=step.name,
                        status="ROLLED_BACK",
                        error_message=str(e)
                    )
                    self.db.add(log)
                    self.db.commit()
                except Exception as rollback_err:
                    logger.error(f"Rollback step {step.name} failed: {rollback_err}")

            req.status = "FAILED"
            req.error_message = str(e)
            self.db.commit()
            raise e

    def _emit_outbox_events(self, tenant_id: str):
        # Publish outbox messages for trial creation
        event_id = str(uuid.uuid4())
        payload = {
            "tenant_id": tenant_id,
            "school_name": self.context["school_name"],
            "slug": self.context["tenant_slug"],
            "occurred_at": datetime.now(UTC).isoformat()
        }
        metadata_dict = {
            "event_id": event_id,
            "correlation_id": str(uuid.uuid4()),
            "causation_id": None,
            "aggregate_id": tenant_id,
            "tenant_id": tenant_id,
            "organization_id": None,
            "occurred_at": datetime.now(UTC).isoformat(),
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
        self.db.add(msg)
