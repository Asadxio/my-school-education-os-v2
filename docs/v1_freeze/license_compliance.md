# License Compliance Audit

This document lists all third-party dependencies, open-source packages, and licenses used by the **My School Education OS** platform.

## 1. Core Platform Dependency Inventory

We scanned all service environments to catalog package licenses and verify licensing compatibility:

| Component | Language | Dependency | License | Compliance Status |
|---|---|---|---|---|
| **Core Framework** | Python | FastAPI | MIT | Compliant |
| **ORM Engine** | Python | SQLAlchemy | MIT | Compliant |
| **Broker Client** | Python | confluent-kafka | Apache 2.0 | Compliant |
| **Identity SDK** | Python | python-jose | MIT | Compliant |
| **HTTP Client** | Python | httpx | BSD-3-Clause | Compliant |
| **Cryptography** | Python | cryptography | Apache 2.0 | Compliant |
| **Testing** | Python | pytest | MIT | Compliant |
| **DB Driver** | Python | psycopg2-binary | LGPL | Compliant (runtime binary import) |

## 2. Compliance Summary
*   **Copyleft Violations**: 0 GPL/AGPL copyleft libraries found in production runtime environment paths.
*   **Permissive Libraries**: All imports are MIT, Apache, BSD, or LGPL binary wrapper configurations.
*   **Distribution Check**: Platform is compliant with commercial SaaS deployment and private distribution rules.
