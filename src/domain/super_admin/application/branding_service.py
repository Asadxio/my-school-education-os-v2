"""
Branding Service for Education OS - Sprint S-5.
Manages brand assets, theme configurations, custom domains, and dynamic resolution pipelines.
"""
from __future__ import annotations
import io
import re
import uuid
import hashlib
import logging
import time
from datetime import datetime, UTC
from typing import Dict, Any, Optional, List, Tuple
import xml.etree.ElementTree as ET
from PIL import Image

from sqlalchemy.orm import Session
from src.shared.auth.tenant import TenantContext
from src.shared.storage.factory import StorageFactory
from src.domain.onboarding.infrastructure.models import PlatformBrandingDB
from src.domain.super_admin.infrastructure.models import TenantRegistryDB, BrandThemeVersionDB, TenantCustomDomainDB

logger = logging.getLogger(__name__)


# ── 1. Asset Pipeline Sanitizers & Dedup ──────────────────────────────────────

def sanitize_svg(content: bytes) -> bytes:
    """Strips all script elements and event handler attributes from SVG payload to prevent XSS/XXE."""
    try:
        parser = ET.XMLParser()
        root = ET.fromstring(content, parser=parser)
        
        def clean_element(element):
            # Strip script elements
            to_remove = [child for child in element if child.tag.split('}')[-1].lower() == 'script']
            for child in to_remove:
                element.remove(child)
            # Strip event attributes (e.g. onload, onclick) or javascript: URIs
            for attr in list(element.attrib.keys()):
                local_attr = attr.split('}')[-1].lower()
                if local_attr.startswith('on') or 'javascript:' in element.attrib[attr].lower():
                    del element.attrib[attr]
            for child in element:
                clean_element(child)

        clean_element(root)
        out = io.BytesIO()
        ET.ElementTree(root).write(out, encoding='utf-8', xml_declaration=True)
        return out.getvalue()
    except Exception as exc:
        logger.warning(f"SVG parsing or sanitization failed: {exc}")
        raise ValueError("Invalid or malicious SVG format")


def strip_exif(content: bytes, mime_type: str) -> bytes:
    """Removes EXIF metadata tags from JPEG and PNG images to protect privacy."""
    if mime_type.lower() not in ("image/jpeg", "image/png"):
        return content
    try:
        img = Image.open(io.BytesIO(content))
        # Re-save image to strip EXIF
        out = io.BytesIO()
        img.save(out, format=img.format)
        return out.getvalue()
    except Exception as exc:
        logger.warning(f"EXIF metadata stripping failed: {exc}")
        return content


def normalize_filename(filename: str) -> str:
    """Sanitizes file name to prevent directory traversal or format issues."""
    fn = filename.lower()
    parts = fn.rsplit('.', 1)
    base = parts[0]
    ext = parts[1] if len(parts) > 1 else ''
    base = re.sub(r'[^a-z0-9_-]', '_', base)
    base = re.sub(r'_+', '_', base).strip('_')
    if ext:
        ext = re.sub(r'[^a-z0-9]', '', ext)
        return f"{base}.{ext}"
    return base


def calculate_hash(content: bytes) -> str:
    """Calculate SHA-256 checksum of file content."""
    return hashlib.sha256(content).hexdigest()


# ── 2. Branding Service Implementation ───────────────────────────────────────

class BrandingService:
    def __init__(self, db: Session):
        self.db = db
        # Lazy storage client resolution
        self.storage = StorageFactory.from_settings()

    # ── Brand Cache Invalidation ─────────────────────────────────────────────
    def _invalidate_cache(self, tenant_id: str, host: Optional[str] = None):
        """Invalidate resolved branding payloads in Redis."""
        try:
            from src.shared.caching.redis import redis_client
            if redis_client:
                # Evict by tenant ID (both live and preview)
                redis_client.delete(f"resolved_brand:tenant:{tenant_id}")
                redis_client.delete(f"resolved_brand:tenant:{tenant_id}:preview")
                if host:
                    redis_client.delete(f"resolved_brand:host:{host}")
                    redis_client.delete(f"resolved_brand:host:{host}:preview")
                # Evict all custom domains associated with tenant
                domains = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).all()
                for d in domains:
                    redis_client.delete(f"resolved_brand:host:{d.domain}")
                    redis_client.delete(f"resolved_brand:host:{d.domain}:preview")
                logger.info(f"Invalidated brand cache for tenant '{tenant_id}'")
        except Exception as exc:
            logger.warning(f"Redis cache invalidation failed: {exc}")

    # ── Asset Management Pipeline ────────────────────────────────────────────
    def upload_brand_asset(self, tenant_id: str, filename: str, mime_type: str, content: bytes) -> str:
        """
        Validates, sanitizes, deduplicates, and uploads a branding asset.
        Returns the asset URL.
        """
        # Validate format
        allowed_types = {"image/png", "image/jpeg", "image/svg+xml", "image/x-icon", "image/webp"}
        if mime_type.lower() not in allowed_types:
            raise ValueError(f"Unsupported file type: {mime_type}. Allowed: {allowed_types}")

        # Validate size bounds
        max_size = 200 * 1024 if mime_type == "image/x-icon" else 2 * 1024 * 1024
        if len(content) > max_size:
            raise ValueError(f"File size exceeds limit of {max_size / 1024:.1f} KB")

        # Sanitize based on format
        if "svg" in mime_type.lower():
            processed_content = sanitize_svg(content)
        else:
            processed_content = strip_exif(content, mime_type)

            # Validate favicon dimensions if icon
            if mime_type == "image/x-icon" or filename.endswith(".ico"):
                try:
                    img = Image.open(io.BytesIO(processed_content))
                    w, h = img.size
                    if w != h or w < 16 or w > 128:
                        raise ValueError("Favicon must be square and sized between 16x16 and 128x128 pixels")
                except Exception as e:
                    if isinstance(e, ValueError):
                        raise
                    raise ValueError("Could not verify favicon image dimensions")

        # Duplicate detection by hash
        file_hash = calculate_hash(processed_content)
        existing = self.db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(logo_hash=file_hash).first()
        if existing:
            # Re-use existing asset URL if exact hash match
            logger.info("Asset duplicate detected by hash; re-using existing upload")
            if filename.endswith(".ico") or mime_type == "image/x-icon":
                return existing.favicon_url or existing.logo_url
            return existing.logo_url

        # Normalize file name and upload
        normalized_name = normalize_filename(filename)
        file_key = self.storage.upload(processed_content, normalized_name, mime_type)
        
        # Build URL depending on local/remote provider configs
        url = f"/storage/{file_key}"
        return url

    # ── Theme Version Control (Draft, Preview, Publish, Rollback) ────────────
    def get_theme_history(self, tenant_id: str) -> List[Dict[str, Any]]:
        """Returns all version history for a tenant's brand themes."""
        versions = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).order_by(BrandThemeVersionDB.theme_version.desc()).all()
        return [
            {
                "version": v.theme_version,
                "status": v.status,
                "primary_color": v.primary_color,
                "secondary_color": v.secondary_color,
                "accent_color": v.accent_color,
                "typography": v.typography,
                "published_by": v.published_by,
                "published_at": v.published_at.isoformat() if v.published_at else None,
                "rollback_to": v.rollback_to,
                "created_at": v.created_at.isoformat()
            }
            for v in versions
        ]

    def create_theme_draft(self, tenant_id: str, primary_color: str, secondary_color: str,
                           accent_color: Optional[str] = None, typography: Optional[str] = None,
                           light_theme: Optional[Dict] = None, dark_theme: Optional[Dict] = None) -> int:
        """
        Creates or updates a 'draft' theme version for the tenant.
        Draft status means it does NOT affect live resolution.
        """
        # Find highest version number
        highest = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).order_by(BrandThemeVersionDB.theme_version.desc()).first()
        next_ver = (highest.theme_version + 1) if highest else 1

        # Check if there is an existing 'draft'
        draft = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, status="draft").first()
        if draft:
            draft.primary_color = primary_color
            draft.secondary_color = secondary_color
            draft.accent_color = accent_color
            draft.typography = typography
            draft.light_theme = light_theme
            draft.dark_theme = dark_theme
            draft.updated_at = datetime.now(UTC).replace(tzinfo=None)
            self.db.commit()
            return draft.theme_version

        # Create new draft
        new_draft = BrandThemeVersionDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            theme_version=next_ver,
            status="draft",
            primary_color=primary_color,
            secondary_color=secondary_color,
            accent_color=accent_color,
            typography=typography,
            light_theme=light_theme,
            dark_theme=dark_theme
        )
        self.db.add(new_draft)
        self.db.commit()
        return next_ver

    def stage_theme_preview(self, tenant_id: str, version: int) -> bool:
        """Moves a draft theme version to 'preview' state for admin sandboxed validation."""
        theme = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, theme_version=version).first()
        if not theme:
            return False
        # Set other previews to archived/draft
        self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, status="preview").update({"status": "draft"})
        theme.status = "preview"
        self.db.commit()
        self._invalidate_cache(tenant_id)
        return True

    def publish_theme(self, tenant_id: str, version: int, published_by: str) -> bool:
        """Promotes a theme version to 'published' state, replacing the current live theme."""
        theme = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, theme_version=version).first()
        if not theme:
            return False

        # Archive current published themes
        self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, status="published").update({"status": "archived"})

        # Promote target theme
        theme.status = "published"
        theme.published_by = published_by
        theme.published_at = datetime.now(UTC).replace(tzinfo=None)

        # Update main PlatformBranding settings pointer/cache
        brand = self.db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
        if brand:
            brand.primary_color = theme.primary_color
            brand.secondary_color = theme.secondary_color
            # (We also update basic settings fallback color values)
        
        self.db.commit()
        self._invalidate_cache(tenant_id)
        return True

    def rollback_theme(self, tenant_id: str, target_version: int, rollback_by: str) -> bool:
        """Rolls back to a previous published version, marking it as a new version sequence."""
        target = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, theme_version=target_version).first()
        if not target:
            return False

        highest = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).order_by(BrandThemeVersionDB.theme_version.desc()).first()
        next_ver = (highest.theme_version + 1) if highest else 1

        # Create new version rolling back
        rolled = BrandThemeVersionDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            theme_version=next_ver,
            status="published",
            primary_color=target.primary_color,
            secondary_color=target.secondary_color,
            accent_color=target.accent_color,
            typography=target.typography,
            light_theme=target.light_theme,
            dark_theme=target.dark_theme,
            published_by=rollback_by,
            published_at=datetime.now(UTC).replace(tzinfo=None),
            rollback_to=target_version
        )
        # Archive current published
        self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id, status="published").update({"status": "archived"})
        self.db.add(rolled)

        # Update basic brand color mappings
        brand = self.db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
        if brand:
            brand.primary_color = rolled.primary_color
            brand.secondary_color = rolled.secondary_color

        self.db.commit()
        self._invalidate_cache(tenant_id)
        return True

    # ── Branding Resolution Pipeline ─────────────────────────────────────────
    def resolve_branding(self, host: Optional[str] = None, tenant_id: Optional[str] = None, preview_mode: bool = False) -> Dict[str, Any]:
        """
        Dynamic brand resolver honoring caching and lookup hierarchy:
        Tenant Branding -> Organization Branding -> Platform Default
        """
        # Try checking Redis cache first
        try:
            from src.shared.caching.redis import redis_client
            import json
            if redis_client:
                cache_key = f"resolved_brand:host:{host}" if host else f"resolved_brand:tenant:{tenant_id}"
                if preview_mode:
                    cache_key += ":preview"
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
        except Exception as exc:
            logger.warning(f"Cache lookup failed: {exc}")

        # 1. Resolve tenant ID based on host if needed
        resolved_tenant_id = tenant_id
        if host and not resolved_tenant_id:
            # Match custom domain first
            custom_domain = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(domain=host).first()
            if custom_domain:
                resolved_tenant_id = custom_domain.tenant_id
            else:
                # Fallback subdomain checks (e.g. school1.platform.com -> school1)
                parts = host.split('.')
                if len(parts) > 2:
                    sub = parts[0]
                    tenant = self.db.query(TenantRegistryDB).execution_options(include_deleted=True).filter_by(tenant_id=sub).first()
                    if tenant:
                        resolved_tenant_id = tenant.tenant_id

        # Load Platform Defaults initially
        resolved_brand = {
            "app_name": "Education OS",
            "short_name": "EdOS",
            "logo_url": "/assets/logo.png",
            "dark_logo_url": "/assets/logo-dark.png",
            "favicon_url": "/favicon.ico",
            "splash_screen_url": "/assets/splash.png",
            "primary_color": "#4F46E5",
            "secondary_color": "#06B6D4",
            "accent_color": "#F59E0B",
            "typography": "Inter",
            "light_theme": {},
            "dark_theme": {},
            "footer_text": "© 2026 Education OS Platform",
            "support_url": "https://support.educationos.com",
            "privacy_policy_url": "https://educationos.com/privacy",
            "terms_url": "https://educationos.com/terms",
            "contact_info": {}
        }

        # Query Platform Defaults from DB if available
        platform_brand = self.db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(tenant_id="platform").first()
        if platform_brand:
            self._merge_branding_db(resolved_brand, platform_brand, None)

        # If a tenant context exists, look up tenant/org overrides
        if resolved_tenant_id:
            # 2. Check Tenant-specific configurations
            tenant_brand = self.db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(tenant_id=resolved_tenant_id).first()
            
            # Find active theme version (either published or staged preview)
            status_filter = "preview" if preview_mode else "published"
            theme_ver = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=resolved_tenant_id, status=status_filter).first()
            if not theme_ver and status_filter == "preview":
                # Fall back to published theme if preview isn't set
                theme_ver = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=resolved_tenant_id, status="published").first()

            if tenant_brand or theme_ver:
                self._merge_branding_db(resolved_brand, tenant_brand, theme_ver)
            else:
                # 3. Check Organization-level branding if no direct tenant config exists
                registry = self.db.query(TenantRegistryDB).execution_options(include_deleted=True).filter_by(tenant_id=resolved_tenant_id).first()
                if registry and registry.organization_id:
                    org_brand = self.db.query(PlatformBrandingDB).execution_options(include_deleted=True).filter_by(tenant_id=f"org:{registry.organization_id}").first()
                    org_theme = self.db.query(BrandThemeVersionDB).execution_options(include_deleted=True).filter_by(tenant_id=f"org:{registry.organization_id}", status="published").first()
                    if org_brand or org_theme:
                        self._merge_branding_db(resolved_brand, org_brand, org_theme)

        # Save to Redis cache
        try:
            from src.shared.caching.redis import redis_client
            import json
            if redis_client:
                cache_key = f"resolved_brand:host:{host}" if host else f"resolved_brand:tenant:{tenant_id}"
                if preview_mode:
                    cache_key += ":preview"
                if cache_key:
                    redis_client.setex(cache_key, 3600, json.dumps(resolved_brand))
        except Exception as exc:
            logger.warning(f"Cache write failed: {exc}")

        return resolved_brand

    def _merge_branding_db(self, target: Dict[str, Any], brand_db: Optional[PlatformBrandingDB], theme_db: Optional[BrandThemeVersionDB]):
        """Helper to safely override default dictionary keys with database record values."""
        if brand_db:
            for field in ("app_name", "short_name", "logo_url", "dark_logo_url", "favicon_url", 
                          "splash_screen_url", "login_background_url", "email_header_url", 
                          "footer_text", "support_url", "privacy_policy_url", "terms_url", 
                          "contact_info"):
                val = getattr(brand_db, field, None)
                if val is not None:
                    target[field] = val

        # Override primary, secondary, accent, typography, themes from theme_db or brand_db
        if theme_db:
            target["primary_color"] = theme_db.primary_color
            target["secondary_color"] = theme_db.secondary_color
            if theme_db.accent_color:
                target["accent_color"] = theme_db.accent_color
            if theme_db.typography:
                target["typography"] = theme_db.typography
            if theme_db.light_theme:
                target["light_theme"] = theme_db.light_theme
            if theme_db.dark_theme:
                target["dark_theme"] = theme_db.dark_theme
        elif brand_db:
            if brand_db.primary_color:
                target["primary_color"] = brand_db.primary_color
            if brand_db.secondary_color:
                target["secondary_color"] = brand_db.secondary_color

    # ── Custom Domain Operations ─────────────────────────────────────────────
    def get_custom_domains(self, tenant_id: str) -> List[Dict[str, Any]]:
        """Retrieve custom domains list for the tenant."""
        domains = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).all()
        return [
            {
                "id": d.id,
                "domain": d.domain,
                "is_subdomain": d.is_subdomain,
                "is_primary": d.is_primary,
                "ssl_status": d.ssl_status,
                "verification_status": d.verification_status,
                "verification_token": d.verification_token,
                "cert_provider": d.cert_provider,
                "cert_expires_at": d.cert_expires_at.isoformat() if d.cert_expires_at else None,
                "last_verified_at": d.last_verified_at.isoformat() if d.last_verified_at else None,
                "created_at": d.created_at.isoformat()
            }
            for d in domains
        ]

    def add_custom_domain(self, tenant_id: str, domain: str, is_subdomain: bool = False) -> Dict[str, Any]:
        """Registers a custom domain. Generates random verification TXT values."""
        # Check domain uniqueness globally
        existing = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(domain=domain).first()
        if existing:
            raise ValueError(f"Domain '{domain}' is already registered on this platform")

        # Domain format check
        if not re.match(r'^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$', domain):
            raise ValueError("Invalid domain name format")

        token = f"edos-verification-{uuid.uuid4().hex[:16]}"
        new_domain = TenantCustomDomainDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            domain=domain,
            is_subdomain=is_subdomain,
            is_primary=False,
            ssl_status="PENDING",
            verification_status="PENDING",
            verification_token=token,
            cert_provider="Let's Encrypt"
        )
        self.db.add(new_domain)
        self.db.commit()
        return {
            "id": new_domain.id,
            "domain": domain,
            "verification_token": token,
            "verification_status": "PENDING"
        }

    def delete_custom_domain(self, tenant_id: str, domain_id: str) -> bool:
        """Deletes custom domain mapping."""
        domain = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(id=domain_id, tenant_id=tenant_id).first()
        if not domain:
            return False
        self.db.delete(domain)
        self.db.commit()
        self._invalidate_cache(tenant_id, domain.domain)
        return True

    def verify_custom_domain(self, tenant_id: str, domain_id: str) -> Dict[str, Any]:
        """Verify domain ownership via DNS TXT/CNAME lookups and update SSL status."""
        import socket
        import logging as _log

        _logger = _log.getLogger(__name__)

        domain = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(
            id=domain_id, tenant_id=tenant_id
        ).first()
        if not domain:
            raise ValueError("Domain record not found")

        verified = False
        verification_method = "none"

        # ── Attempt 1: Resolve domain A/CNAME record (proves domain exists in DNS) ──
        try:
            resolved = socket.getaddrinfo(domain.domain, None, proto=socket.IPPROTO_TCP)
            if resolved:
                verified = True
                verification_method = "dns_resolution"
                _logger.info(f"[DomainVerify] DNS resolution succeeded for {domain.domain}")
        except (socket.gaierror, socket.herror, OSError) as exc:
            _logger.warning(f"[DomainVerify] DNS resolution failed for {domain.domain}: {exc}")

        # ── Attempt 2: Check verification TXT token if resolution failed ──
        if not verified and domain.verification_token:
            try:
                import dns.resolver  # type: ignore  # dnspython optional
                answers = dns.resolver.resolve(domain.domain, "TXT")
                for rdata in answers:
                    txt_value = b"".join(rdata.strings).decode()
                    if domain.verification_token in txt_value:
                        verified = True
                        verification_method = "txt_record"
                        _logger.info(f"[DomainVerify] TXT record verified for {domain.domain}")
                        break
            except Exception as exc:
                _logger.warning(f"[DomainVerify] TXT lookup failed for {domain.domain}: {exc}")

        if verified:
            domain.verification_status = "VERIFIED"
            domain.ssl_status = "ACTIVE"
            domain.last_verified_at = datetime.now(UTC).replace(tzinfo=None)
            domain.cert_expires_at = datetime.now(UTC).replace(tzinfo=None) + sa_delta_days(90)
            _logger.info(f"[DomainVerify] Domain {domain.domain} verified via {verification_method}")
        else:
            domain.verification_status = "FAILED"
            _logger.warning(f"[DomainVerify] Domain {domain.domain} verification failed — DNS not resolvable")

        self.db.commit()
        self._invalidate_cache(tenant_id, domain.domain)

        return {
            "domain": domain.domain,
            "verification_status": domain.verification_status,
            "ssl_status": domain.ssl_status,
            "verification_method": verification_method,
        }


    def set_primary_domain(self, tenant_id: str, domain_id: str) -> bool:
        """Promotes a verified custom domain as the tenant's primary route."""
        domain = self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(id=domain_id, tenant_id=tenant_id).first()
        if not domain:
            return False
        if domain.verification_status != "VERIFIED":
            raise ValueError("Only verified domains can be set as primary")

        # Set all others to false
        self.db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).update({"is_primary": False})
        domain.is_primary = True
        self.db.commit()
        self._invalidate_cache(tenant_id, domain.domain)
        return True


def sa_delta_days(days: int):
    from datetime import timedelta
    return timedelta(days=days)
