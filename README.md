# My School Education OS
## Centralized School ERP & CRM Enterprise SaaS Platform
### Version: 1.1.0 (Stable Release)

[![CI Pipeline](https://github.com/Asadxio/school-education-os/actions/workflows/ci.yml/badge.svg)](https://github.com/Asadxio/school-education-os/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

My School Education OS is a production-grade, multi-tenant enterprise Software-as-a-Service (SaaS) platform designed from the ground up to unify all administrative, financial, academic, and customer relationship operations of a modern educational institution.

---

## 1. Key Features Overview

*   **Advanced Dynamic Dashboards**: 12 custom role-based dashboards (Super Admin, Parent, Student, Teacher, Principal, Accountant, HR, Librarian, Transport, CRM Agent, Support Agent) with configurable widgets, reordering, and visibility panel preferences.
*   **Decoupled Bounded Contexts**: Strictly isolated DDD context domains preventing circular database dependencies.
*   **Enterprise Integration Platform**: Centralized integration adapters under `src/domain/integrations/` for Razorpay, Google OAuth, Firebase Push FCM, SendGrid, and Google Meet with circuit breakers, fallbacks, and usage logs.
*   **Notification Center**: Dynamic category filter search inbox (Academic, Finance, Attendance, Transport, Emergency, CRM, System) and preferences.
*   **Offline Synchronization Engine**: SQLite-backed mobile event queue simulating retry loops and connection check listeners.

---

## 2. Technology Stack & Frameworks

*   **Backend**: Python, FastAPI, SQLAlchemy ORM, Alembic migrations, PostgreSQL database, Redis caching.
*   **Frontend**: Next.js, React, Tailwind CSS, Lucide icons, TanStack React Query.
*   **Mobile client**: React Native, Expo, SQLite local storage.
*   **Infrastructure**: Docker Compose, Kubernetes manifests, OpenTelemetry tracing, Prometheus monitoring.

---

## 3. Directory Layout

```
/apps
  ├── web/           # Next.js web application frontend
  └── mobile/        # React Native / Expo mobile application client
/src
  ├── domain/        # Backend DDD bounded contexts (Admissions, Billing, integrations)
  └── shared/        # Shared kernel (auth, event bus, outbox, logging)
/docs                # Operations guides, ADRs, and release manifests
/tests               # Pytest suite (unit, integration, and architecture tests)
```

---

## 4. Setup & Running Locally

### Prerequisites
*   Python 3.11+
*   Node.js 18+
*   Docker & Docker Compose

### Step 1: Clone and Configure Environment
Copy `.env.example` to `.env` and fill in configurations:
```bash
cp .env.example .env
```

### Step 2: Running Backend API
```bash
pip install -r requirements.txt
python src/main.py
```

### Step 3: Running Web Frontend
```bash
cd apps/web
npm install
npm run dev
```

### Step 4: Running Mobile App
```bash
cd apps/mobile
npm install
npm run start
```

---

## 5. Running Verification Checks

*   **Backend tests**:
    ```bash
    python -m pytest
    ```
*   **Mobile Type check**:
    ```bash
    cd apps/mobile && npm run typecheck
    ```

---

## 6. Continuous Integration & Production Deployment

### GitHub Actions CI/CD Pipeline
Our master workflow is configured in `.github/workflows/ci-cd.yml`:
- **Automated Testing**: Runs pytest suite and Python integrity checks.
- **Multi-App Build Pipeline**: Builds `apps/web`, `apps/marketing`, `apps/docs`, and `apps/status`.
- **Dependency Caching**: Utilizes Node and Pip caching to optimize build times.

### Required Secrets for Automated Netlify Deployment
Configure the following secrets in GitHub Repository Settings (`Settings -> Secrets and variables -> Actions`):
- `NETLIFY_AUTH_TOKEN`: Netlify Personal Access Token.
- `NETLIFY_SITE_ID_WEB`: Site ID for `myschool-app`.
- `NETLIFY_SITE_ID_MARKETING`: Site ID for `myschool-marketing`.
- `NETLIFY_SITE_ID_DOCS`: Site ID for `myschool-docs`.
- `NETLIFY_SITE_ID_STATUS`: Site ID for `myschool-status`.

---

## 7. License & Community Guidelines

Distributed under the MIT License. See [LICENSE](LICENSE) for details.
Please review our [Contributing Guidelines](CONTRIBUTING.md), [Security Policy](SECURITY.md), and [Code of Conduct](CODE_OF_CONDUCT.md).

