# Public Developer Platform & OpenAPIs

This document outlines the API Gateway configurations, OAuth2 client settings, and GraphQL query interfaces.

## 1. OAuth2 Application Mappings

External developers connect applications through standard auth loops:

```
[Developer Portal] ──► [Register OAuth App] ──► [Generate Client ID & Secret]
                                                       │
                                                       ▼
[Keycloak Access Token] ◄── [Token Endpoint POST] ◄── [Authenticate]
```

## 2. API Key Management

*   **Generation**: Developer generates keys via the developer portal.
*   **Header Name**: `X-API-Key`
*   **Validation**: Keycloak validation cache maps active keys to tenant IDs and scopes.
*   **Scopes**: Fine-grained permissions limit queries:
    *   `students:read`: View student lists.
    *   `payments:write`: Log payment transactions.

## 3. OpenAPI Schemas & GraphQL
*   **OpenAPI Code Generator**: Every update automatically recompiles the API schemas catalog and builds SDK packages.
*   **GraphQL Gateway**: Bundles microservice queries into a single gateway endpoint to optimize mobile data payloads.
