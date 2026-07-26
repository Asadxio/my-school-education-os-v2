# Integration Security & Encryption Policies

This document details the credentials encryption, token rotation, and secret manager configurations.

## 1. Secrets Manager Abstraction

Third-party API credentials (Stripe tokens, Twilio keys) are never stored in plaintext. The configuration service consumes the `ISecretResolver` interface:

*   **Google Secret Manager / Vault**: Core production credential store.
*   **Environment Variables**: Config fallback during local docker testing.

## 2. Credentials Encryption (DB Storage)

If credentials are saved in the database for dynamic tenant setup:

*   **Encryption Algorithm**: AES-256-GCM.
*   **Key Source**: Encrypted with a master key loaded from environment variables during startup.
*   **Vector (IV)**: Generated uniquely per record, stored alongside the payload in the database.

## 3. Webhook Security and Signature Checks
*   **Replay Attack Protection**: All webhooks verify signature timestamps to reject requests older than 5 minutes.
*   **Least Privilege**: Keycloak tokens issued to developer apps are locked to specific scopes, ensuring zero bypasses to other tenant records.
