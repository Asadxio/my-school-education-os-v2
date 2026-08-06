# Security Policy — My School Education OS

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

We take system security seriously. If you discover a potential security vulnerability, please do NOT create a public issue.

Instead, please send an email to **security@myschool-education.com** containing:
- Description of the vulnerability and impact.
- Step-by-step instructions or proof-of-concept script.
- Target endpoints or components affected.

We acknowledge security disclosures within 48 hours and work to issue fixes promptly.

## Security Practices
- All API communication enforces TLS 1.3 encryption.
- Multi-tenant data is logically isolated via database repository context filters.
- Sensitive environment variables and secrets must be injected via secure Secret Managers (`NETLIFY_AUTH_TOKEN`, `DATABASE_URL`, `KEYCLOAK_CLIENT_SECRET`).
