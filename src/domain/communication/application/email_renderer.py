"""
Email Rendering Abstraction and Providers for Education OS - Sprint S-5.
Allows dynamic white-label wrapper branding on notification emails.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any

class EmailTemplateProvider(ABC):
    @abstractmethod
    def render_email(self, title: str, body: str, brand_config: Dict[str, Any]) -> str:
        """
        Wraps notification text inside an HTML template styled with brand assets and colors.
        """
        pass


class DefaultHTMLProvider(EmailTemplateProvider):
    """
    Standard responsive HTML email provider using brand assets.
    """
    def render_email(self, title: str, body: str, brand_config: Dict[str, Any]) -> str:
        primary_color = brand_config.get("primary_color", "#4F46E5")
        secondary_color = brand_config.get("secondary_color", "#06B6D4")
        logo_url = brand_config.get("logo_url") or "/assets/logo.png"
        app_name = brand_config.get("app_name", "Education OS")
        typography = brand_config.get("typography", "Inter")
        footer_text = brand_config.get("footer_text", "© 2026 Education OS")
        support_url = brand_config.get("support_url", "#")
        privacy_url = brand_config.get("privacy_policy_url", "#")
        terms_url = brand_config.get("terms_url", "#")

        html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{title}</title>
  <style>
    body {{
      font-family: '{typography}', sans-serif;
      background-color: #f3f4f6;
      margin: 0;
      padding: 0;
    }}
    .email-container {{
      max-width: 600px;
      margin: 20px auto;
      background-color: #ffffff;
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }}
    .header {{
      background-color: {primary_color};
      padding: 24px;
      text-align: center;
      border-bottom: 4px solid {secondary_color};
    }}
    .header img {{
      max-height: 48px;
      vertical-align: middle;
    }}
    .header-title {{
      color: #ffffff;
      font-size: 20px;
      font-weight: bold;
      margin-left: 10px;
      display: inline-block;
      vertical-align: middle;
    }}
    .content {{
      padding: 32px 24px;
      color: #1f2937;
      line-height: 1.6;
    }}
    .content h2 {{
      margin-top: 0;
      color: {primary_color};
      font-size: 22px;
    }}
    .footer {{
      background-color: #f9fafb;
      padding: 24px;
      text-align: center;
      font-size: 12px;
      color: #6b7280;
      border-top: 1px solid #e5e7eb;
    }}
    .footer a {{
      color: {primary_color};
      text-decoration: none;
      margin: 0 8px;
    }}
  </style>
</head>
<body>
  <div class="email-container">
    <div class="header">
      <img src="{logo_url}" alt="logo" onerror="this.style.display='none'" />
      <span class="header-title">{app_name}</span>
    </div>
    <div class="content">
      <h2>{title}</h2>
      <div>{body}</div>
    </div>
    <div class="footer">
      <p>{footer_text}</p>
      <p>
        <a href="{support_url}">Support</a> | 
        <a href="{privacy_url}">Privacy Policy</a> | 
        <a href="{terms_url}">Terms of Service</a>
      </p>
    </div>
  </div>
</body>
</html>
"""
        return html


# Pluggable factory accessor
_email_provider: EmailTemplateProvider = DefaultHTMLProvider()

def get_email_provider() -> EmailTemplateProvider:
    global _email_provider
    return _email_provider

def set_email_provider(provider: EmailTemplateProvider):
    global _email_provider
    _email_provider = provider

def render_branded_email(db: Any, tenant_id: str, title: str, body: str) -> str:
    """Resolves tenant branding dynamically and wraps the email body in HTML."""
    from src.domain.super_admin.application.branding_service import BrandingService
    service = BrandingService(db)
    brand_config = service.resolve_branding(tenant_id=tenant_id)
    provider = get_email_provider()
    return provider.render_email(title, body, brand_config)
