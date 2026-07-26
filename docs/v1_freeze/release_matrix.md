# Release & Compatibility Matrix
## Release Target: v1.0.0

This matrix defines the supported systems, environments, and version boundaries for the **My School Education OS** v1.0.0 release.

## 1. Supported Client Software

| Platform | Recommended Version | Minimum Version | Notes |
|---|---|---|---|
| **Web Browsers** | Chrome 120+, Safari 17+, Firefox 120+ | Chrome 100, Safari 15 | Requires HTML5 & ESM support. |
| **Android OS** | Android 14 (API 34) | Android 10 (API 29) | Target version for Mobile App. |
| **iOS / iPadOS** | iOS 17 | iOS 15 | Target version for Apple Mobile App.|

## 2. Supported Infrastructure Stack

| Component | Target Version | Compatible Range | Sizing Requirements |
|---|---|---|---|
| **Host OS** | Ubuntu 22.04 LTS | Linux Kernel 5.15+ | 64-bit Architecture. |
| **Docker Engine**| `24.0.7` | `20.10.x` to `26.x` | Requires docker compose v2. |
| **Kubernetes** | `1.28.x` | `1.26` to `1.29` | Helm v3.12+ required. |
| **PostgreSQL** | `15.5` | `14.x` to `16.x` | Requires `uuid-ossp` extension. |
| **Redis** | `7.2` | `6.2` to `7.x` | Memory policy: volatile-lru. |
| **Keycloak** | `22.0.5` | `21.x` to `24.x` | Master token config required. |
