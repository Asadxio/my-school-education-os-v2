"""
FastAPI Branding API Router for Education OS - Sprint S-5.
All endpoints enforce strict tenant isolation using TenantContext.
"""
from __future__ import annotations
import logging
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.shared.auth.dependencies import require_role
from src.shared.auth.tenant import TenantContext
from src.domain.super_admin.application.branding_service import BrandingService
from src.domain.onboarding.infrastructure.models import PlatformBrandingDB

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/branding", tags=["branding"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Pydantic Request/Response DTOs ──────────────────────────────────────────

class UpdateBrandingRequest(BaseModel):
    app_name: Optional[str] = None
    short_name: Optional[str] = None
    logo_url: Optional[str] = None
    dark_logo_url: Optional[str] = None
    favicon_url: Optional[str] = None
    splash_screen_url: Optional[str] = None
    login_background_url: Optional[str] = None
    email_header_url: Optional[str] = None
    footer_text: Optional[str] = None
    support_url: Optional[str] = None
    privacy_policy_url: Optional[str] = None
    terms_url: Optional[str] = None
    contact_info: Optional[Dict[str, Any]] = None

class CreateThemeDraftRequest(BaseModel):
    primary_color: str
    secondary_color: str
    accent_color: Optional[str] = None
    typography: Optional[str] = None
    light_theme: Optional[Dict[str, Any]] = None
    dark_theme: Optional[Dict[str, Any]] = None

class CustomDomainRequest(BaseModel):
    domain: str
    is_subdomain: bool = False


# ── Public Endpoint ─────────────────────────────────────────────────────────

@router.get("/resolve")
def resolve_branding(
    host: Optional[str] = None,
    tenant_id: Optional[str] = None,
    preview: bool = False,
    db: Session = Depends(get_db)
):
    """
    Public resolution API. Resolves branding styles based on Host domain, subdomain, or tenant ID.
    Supports preview sandbox mode when requested by authorized clients.
    """
    service = BrandingService(db)
    try:
        resolved = service.resolve_branding(host=host, tenant_id=tenant_id, preview_mode=preview)
        return resolved
    except Exception as exc:
        logger.error(f"Failed to resolve branding: {exc}")
        raise HTTPException(status_code=500, detail="Internal branding engine error")


# ── Authorized Endpoints (Enforces Tenant Isolation) ───────────────────────

@router.get("/active")
def get_active_branding(
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Get active branding configuration for current tenant."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    resolved = service.resolve_branding(tenant_id=tenant_id)
    return resolved


@router.put("")
def update_branding(
    payload: UpdateBrandingRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Updates basic white-label branding configurations."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    brand = db.query(PlatformBrandingDB).filter_by(tenant_id=tenant_id).first()
    if not brand:
        brand = PlatformBrandingDB(tenant_id=tenant_id)
        db.add(brand)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(brand, field, value)

    db.commit()

    service = BrandingService(db)
    service._invalidate_cache(tenant_id)

    return {"status": "success", "message": "Branding settings updated successfully"}


@router.post("/assets")
async def upload_brand_asset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """
    Uploads logo/favicon/splash screen images.
    Enforces format, size, SVG sanitization, EXIF removal, and hash deduplication.
    """
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    content = await file.read()
    service = BrandingService(db)
    try:
        asset_url = service.upload_brand_asset(
            tenant_id=tenant_id,
            filename=file.filename or "asset",
            mime_type=file.content_type or "image/png",
            content=content
        )
        return {"status": "success", "url": asset_url}
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        logger.error(f"Asset upload failed: {exc}")
        raise HTTPException(status_code=500, detail="Failed to upload asset")


# ── Theme Staging & Rollback ───────────────────────────────────────────────

@router.get("/history")
def get_theme_history(
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """List theme revision history for the current tenant."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    return service.get_theme_history(tenant_id)


@router.post("/draft")
def create_theme_draft(
    payload: CreateThemeDraftRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Creates a new theme configuration draft version."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    version = service.create_theme_draft(
        tenant_id=tenant_id,
        primary_color=payload.primary_color,
        secondary_color=payload.secondary_color,
        accent_color=payload.accent_color,
        typography=payload.typography,
        light_theme=payload.light_theme,
        dark_theme=payload.dark_theme
    )
    return {"status": "success", "theme_version": version, "message": "Draft created successfully"}


@router.post("/preview/{version}")
def stage_theme_preview(
    version: int,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Moves a draft theme version to sandboxed preview mode."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    ok = service.stage_theme_preview(tenant_id, version)
    if not ok:
        raise HTTPException(status_code=404, detail="Theme version not found")
    return {"status": "success", "message": f"Theme version {version} moved to preview status"}


@router.post("/publish/{version}")
def publish_theme(
    version: int,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Promotes a theme version to published (live resolution)."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    user_id = claims.get("sub", "system")
    ok = service.publish_theme(tenant_id, version, published_by=user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Theme version not found")
    return {"status": "success", "message": f"Theme version {version} published successfully"}


@router.post("/rollback/{version}")
def rollback_theme(
    version: int,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Rolls back the active theme to a previously published revision."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    user_id = claims.get("sub", "system")
    ok = service.rollback_theme(tenant_id, version, rollback_by=user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Theme version not found")
    return {"status": "success", "message": f"Rolled back to theme version {version} successfully"}


# ── Domain Management ───────────────────────────────────────────────────────

@router.get("/domains")
def get_custom_domains(
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Lists custom domains associated with the tenant."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    return service.get_custom_domains(tenant_id)


@router.post("/domains")
def add_custom_domain(
    payload: CustomDomainRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Registers a new custom domain with the tenant."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    try:
        domain = service.add_custom_domain(tenant_id, payload.domain, payload.is_subdomain)
        return {"status": "success", "domain": domain}
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))


@router.delete("/domains/{domain_id}")
def delete_custom_domain(
    domain_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Removes a custom domain mapping."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    ok = service.delete_custom_domain(tenant_id, domain_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Domain mapping not found")
    return {"status": "success", "message": "Custom domain removed successfully"}


@router.post("/domains/{domain_id}/verify")
def verify_custom_domain(
    domain_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Triggers verification of DNS TXT or CNAME verification parameters."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    try:
        verify_status = service.verify_custom_domain(tenant_id, domain_id)
        return {"status": "success", "verification": verify_status}
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))


@router.post("/domains/{domain_id}/primary")
def set_primary_domain(
    domain_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "Super Admin"]))
):
    """Promotes a verified custom domain to primary routing status."""
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Missing active tenant context")

    service = BrandingService(db)
    try:
        ok = service.set_primary_domain(tenant_id, domain_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Domain not found")
        return {"status": "success", "message": "Set primary domain successfully"}
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
