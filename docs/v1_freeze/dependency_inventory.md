# Dependency Inventory & Licenses — Version 1.0
## My School Education OS

This inventory documents all standard Python package dependencies, exact version bindings, and licensing compliance.

---

## 1. Third-Party Packages Directory

The platform utilizes open-source components under non-restrictive licensing (MIT, BSD, Apache 2.0). GPL-licensed dependencies are prohibited in the core app.

| Package Name | Exact Pinned Version | License | Primary Purpose in Platform |
|---|---|---|---|
| `fastapi` | `0.110.0` | MIT | REST API Framework & Routing |
| `uvicorn` | `0.28.0` | BSD-3-Clause | ASGI Server Gateway |
| `sqlalchemy` | `2.0.28` | MIT | Object-Relational Mapper & Interceptor |
| `alembic` | `1.13.1` | MIT | Schema migration version tracker |
| `pydantic` | `2.6.4` | MIT | Request validation & DTO serialization |
| `redis` | `5.0.3` | MIT | Caching and single flight queue connection |
| `confluent-kafka` | `2.3.0` | Apache-2.0 | Apache Kafka Event Bus producer/consumer |
| `python-jose` | `3.3.0` | MIT | JWT token encoding & signature decoding |
| `pillow` | `10.2.0` | HPND | Image parsing & EXIF metadata stripping |
| `cryptography` | `42.0.5` | Apache-2.0 / BSD | Low-level cryptographic validation keys |
| `prometheus-client` | `0.20.0` | Apache-2.0 | Exposing runtime and worker metrics |

---

## 2. Docker Base Images

To guarantee stability and avoid configuration drift:
* Base images are pinned to immutable digest hashes instead of generic tag aliases.
* Docker production containers are built from:
  ```text
  python:3.11-slim-bookworm@sha256:d8b2d1844b20755e7146522c0e86b03387b3227918a562ef142a78f8cb00dc51
  ```

---

## 3. Compliance and Security Scans

* **License Check**: Automated license checks verify that all imports strictly fall within approved permissive licenses.
* **Vulnerability Scanning**: Base image builds are automatically scanned for CVEs using Snyk/Trivy tools before deploy promotion.
