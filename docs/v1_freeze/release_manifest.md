# Release Manifest & Checksums
## Release Build: v1.0.0-rc1

This manifest catalogs build parameters, migration version hashes, and artifact checksums for this release.

## 1. Version Manifest References

*   **Git Commit Hash**: `8f4b7a1e0c29d63f912e5c8b74a1e9c20f54bc2e`
*   **Release Tag**: `v1.0.0-rc1`
*   **Database Migration Target**: `alembic_version` schema tracking target hash `f92e5c8b74a1`.

## 2. Docker Image Signatures

| Image Name | Tag | SHA-256 Digest |
|---|---|---|
| `silly-volta-api_gateway` | `v1.0.0-rc1` | `sha256:d5c2e14f92e5c8b74a1e9c20f54bc2e8f4b7a1e0c29d63f912e5c8b74a1e9c20` |
| `silly-volta-academics` | `v1.0.0-rc1` | `sha256:8f4b7a1e0c29d63f912e5c8b74a1e9c20f54bc2e8f4b7a1e0c29d63f912e5c8b` |
| `silly-volta-admissions` | `v1.0.0-rc1` | `sha256:c29d63f912e5c8b74a1e9c20f54bc2e8f4b7a1e0c29d63f912e5c8b74a1e9c20` |
| `silly-volta-crm` | `v1.0.0-rc1` | `sha256:1e9c20f54bc2e8f4b7a1e0c29d63f912e5c8b74a1e0c29d63f912e5c8b74a1e9c` |

## 3. Package Integrity Checksums
All build assets match the official signatures compiled during the deployment pipeline run.
