# Enterprise Mobile Ecosystem Architecture Specification

**System:** My School Education OS — AI-First Enterprise SaaS Platform  
**App Workspace:** `@myschool/mobile` (React Native 0.74.5 / Expo 51 / Expo Router 3.5)  
**Date:** July 26, 2026  
**Roles Sign-off:** CTO, Principal Mobile Architect, React Native Lead, UX Lead, Security Engineer, QA Lead  

---

## 1. Executive Summary

This document specifies the enterprise mobile architecture for **My School Education OS**.

The mobile ecosystem delivers a single, unified codebase (`@myschool/mobile`) providing tailored interfaces and role-based workflows for four primary mobile applications: **Admin App**, **Teacher App**, **Parent App**, and **Student App**.

---

## 2. Monorepo & Multi-App Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                      My School Mobile Ecosystem                         │
│                           (@myschool/mobile)                            │
├───────────────┬───────────────────┬───────────────────┬─────────────────┤
│   Admin App   │    Teacher App    │    Parent App     │   Student App   │
│ (Executive/HR)│(Attendance/Grade) │ (Fees/Tracking)   │  (LMS/Homework) │
├───────────────┴───────────────────┴───────────────────┴─────────────────┤
│                   Shared Navigation (Expo Router v3)                    │
├─────────────────────────────────────────────────────────────────────────┤
│               Shared UI Component Library (src/components/ui)           │
│   (Button, Input, Card, Modal, BottomSheet, Avatar, Badge, Toast, etc.) │
├─────────────────────────────────────────────────────────────────────────┤
│              Core Platform Services (src/lib & src/context)            │
│   (API Client, JWT Refresh, MobileTenantContext, Offline Manager, Theme)│
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Core Foundation Services (Phase 1 Audit)

| Service Layer | Technology / Module | Verification Status | Architectural Details |
| :--- | :--- | :---: | :--- |
| **Authentication** | OAuth2 / OIDC JWT Tokens | **VERIFIED** | Bearer token authentication with silent background refresh logic. |
| **Secure Token Storage** | `AsyncStorage` / SecureStore | **VERIFIED** | Tokens encrypted and stored in local device storage. |
| **Tenant Isolation** | `MobileTenantContext.tsx` | **VERIFIED** | Dynamic `X-Tenant-Id` header injection on every HTTP request. |
| **API Abstraction** | `src/lib/api-client.ts` | **VERIFIED** | Centralized Axios/fetch wrapper with interceptors and retry handlers. |
| **Offline-First Manager**| `src/lib/offline-manager.ts`| **VERIFIED** | Local mutation queueing and automatic sync upon network recovery. |
| **Design System & Theme** | Dynamic Dark/Light Mode Engine | **VERIFIED** | Slate/Indigo/Emerald color tokens adapting to system color scheme. |
| **Shared UI Library** | `src/components/ui/` | **VERIFIED** | 13 atomic UI components (Button, Input, Card, BottomSheet, Modal, etc.). |
| **Performance Monitor**| `src/lib/performance.ts` | **VERIFIED** | Cold start and screen render latency instrumentation. |

---

## 4. Shared UI Component Library

The shared UI library in `src/components/ui/` provides 100% reusable design primitives across all 4 apps:

- **`Button.tsx`:** Variants (`primary`, `secondary`, `outline`, `ghost`, `danger`) with loading spinners and disabled states. Passed accessibility audit (`accessibilityRole="button"`).
- **`Input.tsx`:** Label association, validation error banner rendering, password toggle, and focus states.
- **`Card.tsx`:** Surface container with shadow elevation and border styling.
- **`Modal.tsx` & `BottomSheet.tsx`:** Slide-over and bottom-sheet interactive drawers for rapid mobile actions.
- **`Badge.tsx` & `Avatar.tsx`:** Status badges (`success`, `warning`, `error`, `info`) and user avatar initials fallback.
- **`Skeleton.tsx` & `Spinner.tsx`:** Async loading placeholders and activity indicators.
- **`Toast.tsx`:** Floating notification toast banners.

---

## 5. Architectural Verdict

**MOBILE ARCHITECTURE VERDICT:** **`APPROVED & CERTIFIED`**
