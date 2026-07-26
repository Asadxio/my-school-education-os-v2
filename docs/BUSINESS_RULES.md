# Enterprise Business & Governance Rules

## 1. Zero Hardcoding Policy
No business configuration may be hardcoded in source code. Specifically forbidden:
- URLs and hostnames
- Colors and design theme hex values
- API Keys, Secrets, and Tokens
- School Names, Logos, or Branding strings
- Languages, currencies, and timezones

## 2. Zero Regression Rule
- Never redesign completed modules without explicit instruction.
- Never remove existing functionality or approved APIs.
- Preserve backward compatibility whenever practical.

## 3. Four-Tier Configuration Cascade
All settings are resolved dynamically through four hierarchical layers:
1. **Environment Configuration**: Process variables (`.env`).
2. **Platform Configuration**: Global defaults and rate limits.
3. **Tenant Configuration**: Institution branding, domain, and localization.
4. **User Preferences**: Individual theme mode and notification preferences.
