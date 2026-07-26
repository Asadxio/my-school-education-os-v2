# Enterprise Integration Architecture
## Version: 1.1

This document outlines the design patterns, boundary rules, and context mapping for the centralized **Enterprise Integration Platform** in **My School Education OS**.

## 1. Adapter Pattern for Decoupled Domains

To protect core ERP business domains (Admissions, Billing, Finance, etc.) from third-party SDK dependencies, all external providers communicate through interfaces and adapters:

```
[Core ERP Module] ──► [Provider Interface] ──► [Adapter Engine] ──► [Third-party SDK]
```

### Boundary Constraints:
*   No direct import of `stripe`, `razorpay`, or `google-api-python-client` is allowed in business domains.
*   All integrations reside strictly under the `src/domain/integrations/` bounded context.
*   ERP modules request services via dependency injection passing abstract interfaces.

## 2. Layers of integrations Bounded Context

The context is structured according to Clean Architecture layers:

```
src/domain/integrations/
├── domain/             # Abstract interfaces (e.g. IPaymentGateway, ISmsSender)
├── application/        # Provider registry, credentials validators, secret resolvers
├── infrastructure/     # concrete SDK adapters (StripeAdapter, WhatsAppBusinessAdapter)
└── presentation/       # Central webhook routes, OAuth callback controllers
```
