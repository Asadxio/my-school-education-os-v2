# Identity Providers & Account Provisioning

This document outlines the SSO configurations, LDAP integrations, and provisioning loops.

## 1. Single Sign-On (SSO) Adapters

The identity platform integrates with enterprise auth systems via Keycloak federation:

*   **Google SSO**: Used for school G-Suite account synchronization.
*   **Azure AD / Microsoft**: Used for Office 365 academic accounts.
*   **SAML / OpenID Connect**: Allows custom authentication gateways for universities and school boards.
*   **LDAP / Active Directory**: Connects local school server credentials databases.

## 2. User Provisioning & Group Sync

To automate student and teacher account provisioning:
*   **Provisioning Loop**: When a student is approved in Admissions, a provisioning task is queued.
*   **SCIM Adapter**: Sends account creation payloads to target systems:
    ```
    [Admissions Approve] ──► [Provisioning Task] ──► [SCIM Client AD/Google Workspace]
    ```
*   **Role Mapping**: Group mappings automatically assign roles:
    *   AD Group `Teachers` -> Keycloak Role `teacher`
    *   AD Group `Students` -> Keycloak Role `student`
