# ADR 0001: Scalable Enterprise Monorepo Structure

- **Status**: Accepted
- **Context**: My School Education OS requires synchronized TypeScript contracts, design tokens, and multi-tenant interfaces between Next.js Web and React Native Expo Mobile apps.
- **Decision**: Adopt an enterprise monorepo structure separating `apps/web`, `apps/mobile`, `backend`, `packages/shared`, `sdk/*`, and `infra`.
- **Consequences**: Single source of truth for API contracts and design tokens; simplified CI/CD orchestration.
