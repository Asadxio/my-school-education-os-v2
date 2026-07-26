# Software Developer Guide — Version 1.0
## My School Education OS

This guide sets coding conventions, design standards, testing protocols, and contribution rules for extending the codebase.

---

## 1. Domain-Driven Design & Layered Layout

Each bounded context under `src/domain/` must strictly respect Clean Architecture boundaries:

```text
domain/
├── domain/                  # Pure Enterprise Entities (no DB or framework imports)
├── application/             # Application Services & Use Case logic
├── infrastructure/          # Database Models, Repositories, Consumers
└── presentation/            # FastAPI Routers, HTTP Request/Response DTOs
```

### Architectural Dependency Rule
* Dependencies must point inward only.
* Code in the `domain` layer must not import from any outer layer.
* Code in the `application` layer can import only from `domain` or `shared`.
* Code in `infrastructure` or `presentation` can import from `domain`, `application`, or `shared`.

---

## 2. Coding & Design Standards

### Repository Pattern Rules
* Direct ORM/SQL queries must not be written inside presentation or application services.
* Use repository abstractions to hide database details.
* Eager loading of relationships must remain opt-in. Never globally define eager loads on SQLAlchemy model definitions; use `options` passing `joinedload`/`selectinload` on repository search actions instead.

### Data Transfer Objects (DTOs)
* Request parameters and response payloads must be encapsulated in Pydantic models.
* Raw ORM database models must never be returned directly to the presentation layer. Convert them to DTOs using `pydantic` validations first.

### Event Integration Guidelines
* To execute inter-domain workflows, save an event in the outbox table inside the caller's database transaction.
* Event consumers must inherit `EventConsumer` and contain idempotent checks (inbox checks) to prevent double processing.

---

## 3. Testing Standards

A test suite is required to validate all new code:
* **Unit Tests**: Pytest tests placed under `tests/`.
* **Integration Tests**: Tests using test databases and client requests to verify routes and event loops.
* **Architecture Tests**: Located under `tests/architecture/`. These check circular references and verify that the onboarding context communicates strictly via outbox/inbox events.

### Running the Test Suite
```bash
# Run all tests with short logs
python -m pytest tests/ -v --tb=short
```

---

## 4. Branching & Contribution Checklist

### Naming Conventions
* **Domain Models**: Suffix with `DB` (e.g. `StudentDB`).
* **Services**: Suffix with `Service` (e.g. `TimetableService`).
* **Repositories**: Suffix with `Repository` (e.g. `AnnouncementRepository`).
* **Event Handlers**: Suffix with `EventConsumer` (e.g. `AcademicsEventConsumer`).

### Pull Request & Review Checklist
Before requesting review, developers must confirm:
- [x] No duplicate domain schemas or models exist.
- [x] Database indexes are defined for all foreign key lookups.
- [x] No circular imports between domains are introduced.
- [x] Code passes `pytest` validation.
- [x] Documentation is updated in `/docs` and `developer_guide.md` if interfaces change.
- [x] There are no hardcoded secrets or leftover TODO comments.
