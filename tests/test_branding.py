import pytest
import io
import json
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from src.main import app
from src.shared.auth.tenant import TenantContext
from src.domain.onboarding.infrastructure.models import PlatformBrandingDB
from src.domain.super_admin.infrastructure.models import TenantRegistryDB, BrandThemeVersionDB, TenantCustomDomainDB
from src.domain.super_admin.application.branding_service import BrandingService, sanitize_svg, strip_exif, normalize_filename
from src.domain.communication.application.email_renderer import render_branded_email, set_email_provider, DefaultHTMLProvider


# Helper mock credentials header for test client requests
def get_auth_headers(tenant_id: str, role: str = "admin") -> dict:
    # Simulates JWT claims format
    return {
        "Authorization": f"Bearer mock-token",
        "X-Tenant-ID": tenant_id
    }


@pytest.fixture
def db_session():
    from src.shared.events.outbox import SessionLocal
    # Clear Redis cache
    try:
        from src.shared.caching.redis import redis_client
        if redis_client:
            redis_client.flushdb()
    except Exception:
        pass
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.query(TenantCustomDomainDB).delete()
        db.query(PlatformBrandingDB).delete()
        db.query(BrandThemeVersionDB).delete()
        db.query(TenantRegistryDB).delete()
        db.commit()
        db.close()


@pytest.fixture(autouse=True)
def mock_auth_verification():
    """Mock the JWT/RBAC dependency layer to inspect headers and simulate role validation."""
    from src.shared.auth.dependencies import require_auth
    from fastapi import Header
    
    # Save the original global override
    old_override = app.dependency_overrides.get(require_auth)
    
    async def mock_require_auth(x_tenant_id: str | None = Header(None)):
        tenant_id = x_tenant_id or "default"
        TenantContext.set_tenant_id(tenant_id)
        return {
            "sub": "test-actor-id",
            "tenant_id": tenant_id,
            "realm_access": {
                "roles": ["Super Admin", "admin"]
            }
        }

    app.dependency_overrides[require_auth] = mock_require_auth
    yield
    # Restore the original global override
    if old_override is not None:
        app.dependency_overrides[require_auth] = old_override
    else:
        app.dependency_overrides.pop(require_auth, None)


# ── 1. Unit Tests for Sanitization and Normalization ─────────────────────────

def test_svg_sanitization():
    dirty_svg = b"""<?xml version="1.0" encoding="utf-8"?>
    <svg version="1.1" xmlns="http://www.w3.org/2000/svg">
        <script>alert('XSS!')</script>
        <circle cx="50" cy="50" r="40" onload="alert('malicious')" />
    </svg>"""
    sanitized = sanitize_svg(dirty_svg)
    assert b"alert" not in sanitized
    assert b"onload" not in sanitized
    assert b"circle" in sanitized


def test_filename_normalization():
    assert normalize_filename("Logo-Oakridge##_2026.PNG") == "logo-oakridge_2026.png"
    assert normalize_filename("../../../etc/passwd") == ".etcpasswd"


# ── 2. Branding Resolution Cascade Tests ─────────────────────────────────────

def test_branding_resolution_cascade(db_session):
    # Setup Default Platform
    db_session.add(PlatformBrandingDB(
        tenant_id="platform",
        logo_url="/platform/logo.png",
        primary_color="#111111",
        secondary_color="#222222"
    ))
    # Setup Tenant B (No specific tenant branding, but belongs to Org A)
    db_session.add(TenantRegistryDB(
        tenant_id="school_b",
        slug="school-b",
        display_name="Oakridge B",
        legal_name="Oakridge B",
        organization_id="org_a"
    ))
    db_session.add(PlatformBrandingDB(
        tenant_id="org:org_a",
        logo_url="/org/logo.png",
        primary_color="#333333",
        secondary_color="#444444"
    ))
    # Setup Tenant C (With specific tenant overrides)
    db_session.add(TenantRegistryDB(
        tenant_id="school_c",
        slug="school-c",
        display_name="Oakridge C",
        legal_name="Oakridge C",
        organization_id="org_a"
    ))
    db_session.add(PlatformBrandingDB(
        tenant_id="school_c",
        logo_url="/school_c/logo.png",
        primary_color="#555555",
        secondary_color="#666666"
    ))
    db_session.commit()

    service = BrandingService(db_session)

    # 1. Platform fallback
    res_platform = service.resolve_branding(tenant_id="non_existent")
    assert res_platform["primary_color"] == "#111111"

    # 2. Org level inheritance (for school_b)
    res_b = service.resolve_branding(tenant_id="school_b")
    assert res_b["primary_color"] == "#333333"
    assert res_b["logo_url"] == "/org/logo.png"

    # 3. Direct Tenant Override (for school_c)
    res_c = service.resolve_branding(tenant_id="school_c")
    assert res_c["primary_color"] == "#555555"
    assert res_c["logo_url"] == "/school_c/logo.png"


# ── 3. Theme Versioning & Rollback Tests ─────────────────────────────────────

def test_theme_versioning_and_rollback(db_session):
    tenant_id = "school_t"
    service = BrandingService(db_session)

    # 1. Create a draft theme version
    ver1 = service.create_theme_draft(
        tenant_id=tenant_id,
        primary_color="#FFAAAA",
        secondary_color="#FFBBBB"
    )
    assert ver1 == 1

    history = service.get_theme_history(tenant_id)
    assert len(history) == 1
    assert history[0]["status"] == "draft"

    # 2. Stage Preview (ver1)
    service.stage_theme_preview(tenant_id, ver1)
    res_preview = service.resolve_branding(tenant_id=tenant_id, preview_mode=True)
    assert res_preview["primary_color"] == "#FFAAAA"

    # Live resolved branding is still default because ver1 is not published yet
    res_live = service.resolve_branding(tenant_id=tenant_id, preview_mode=False)
    assert res_live["primary_color"] != "#FFAAAA"

    # 3. Publish Theme (ver1)
    service.publish_theme(tenant_id, ver1, published_by="admin-user")
    res_live_post = service.resolve_branding(tenant_id=tenant_id, preview_mode=False)
    assert res_live_post["primary_color"] == "#FFAAAA"

    # 4. Create another version (ver2) and publish it
    ver2 = service.create_theme_draft(
        tenant_id=tenant_id,
        primary_color="#CCFFAA",
        secondary_color="#DDFFBB"
    )
    service.publish_theme(tenant_id, ver2, published_by="admin-user")
    res_live_v2 = service.resolve_branding(tenant_id=tenant_id)
    assert res_live_v2["primary_color"] == "#CCFFAA"

    # 5. Rollback to version 1
    service.rollback_theme(tenant_id, ver1, rollback_by="admin-user")
    res_rolled = service.resolve_branding(tenant_id=tenant_id)
    assert res_rolled["primary_color"] == "#FFAAAA"


# ── 4. Custom Domain Verification & SSL Mock ────────────────────────────────

def test_custom_domains_verification(db_session):
    tenant_id = "school_d"
    service = BrandingService(db_session)

    # Add custom domain
    dom_info = service.add_custom_domain(tenant_id, "portal.oakridge.edu")
    assert dom_info["domain"] == "portal.oakridge.edu"
    assert dom_info["verification_status"] == "PENDING"

    # Re-adding same domain should fail
    with pytest.raises(ValueError):
        service.add_custom_domain("other_tenant", "portal.oakridge.edu")

    # Verify domain
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, '', ('127.0.0.1', 0))]):
        verify_res = service.verify_custom_domain(tenant_id, dom_info["id"])
    assert verify_res["verification_status"] == "VERIFIED"
    assert verify_res["ssl_status"] == "ACTIVE"

    # Set as primary
    service.set_primary_domain(tenant_id, dom_info["id"])
    domains = service.get_custom_domains(tenant_id)
    assert domains[0]["is_primary"] is True


# ── 5. Email Templates Rendering Integration ────────────────────────────────

def test_branded_email_rendering(db_session):
    db_session.add(PlatformBrandingDB(
        tenant_id="school_e",
        logo_url="/email/logo.png",
        primary_color="#E0E0E0",
        app_name="Gems Academy"
    ))
    db_session.commit()

    html = render_branded_email(db_session, "school_e", "Onboarding Verified", "Your school registration is approved.")
    assert "Gems Academy" in html
    assert "#E0E0E0" in html
    assert "Your school registration is approved." in html


# ── 6. API Integration Tests ────────────────────────────────────────────────

def test_api_active_branding_isolation(db_session):
    client = TestClient(app)

    # Seed different branding configurations for tenant_x and tenant_y
    db_session.add(PlatformBrandingDB(tenant_id="tenant_x", app_name="Oakridge X", primary_color="#123456"))
    db_session.add(PlatformBrandingDB(tenant_id="tenant_y", app_name="Greenwood Y", primary_color="#654321"))
    db_session.commit()

    # Query active branding as tenant_x
    TenantContext.set_tenant_id("tenant_x")
    response_x = client.get("/api/v1/branding/active", headers={"X-Tenant-ID": "tenant_x"})
    assert response_x.status_code == 200
    assert response_x.json()["app_name"] == "Oakridge X"

    # Query active branding as tenant_y
    TenantContext.set_tenant_id("tenant_y")
    response_y = client.get("/api/v1/branding/active", headers={"X-Tenant-ID": "tenant_y"})
    assert response_y.status_code == 200
    assert response_y.json()["app_name"] == "Greenwood Y"


def test_api_upload_limits(db_session):
    client = TestClient(app)
    TenantContext.set_tenant_id("tenant_x")

    # Upload file exceeding limits
    too_large_content = b"x" * (3 * 1024 * 1024) # 3MB (limit is 2MB)
    response = client.post(
        "/api/v1/branding/assets",
        files={"file": ("large_logo.png", too_large_content, "image/png")}
    )
    assert response.status_code == 400
    assert "size" in response.json()["detail"]
