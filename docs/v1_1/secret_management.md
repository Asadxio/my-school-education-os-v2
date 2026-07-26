# Secret Management & Token Rotation

This document outlines the API secret storage framework, KMS decryption, and rotation rules.

## 1. Secrets Provider Abstraction

We decouple credentials retrieval through a clean `ISecretResolver` layer:

```
[Service Request] ──► [ISecretResolver]
                              │
               ┌──────────────┴──────────────┐
               ▼                             ▼
   [Local Env (Development)]     [Vault / GSM (Production)]
```

## 2. Token Rotation Policy
*   **OAuth Access Tokens**: Automatically rotated using Keycloak token refresh loops (refresh token lifetime set to 30 days).
*   **Third-party API Keys**: System triggers email alerts to tenant admins 30 days prior to certificate/credential expiry.
*   **Database Credentials**: Rotated hourly using automated Vault engine scripts.
