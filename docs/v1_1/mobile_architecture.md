# Mobile Platform Architecture & Inward Dependencies
## Version: 1.1

This document outlines the React Native / Expo structural layout, navigation routing system, deep linking specifications, and local databases.

## 1. Directory Structure

The mobile package follows a modular architecture under `apps/mobile/src/`:

```
src/
├── components/      # Design System controls (Buttons, Cards, bottom sheets)
├── navigation/      # React Navigation configurations (Tabs, Stack)
├── screens/         # Screen wrappers (Dashboard, Profile, Homework)
├── context/         # Auth state, Offline Sync provider
├── lib/             # SQLite connection, API client HTTPX wrappers
└── shared/          # TypeScript contracts and constants
```

## 2. Navigation Routing & Deep Links

We implement a nested Navigation System:
*   **Root Stack**: Switch between `AuthStack` (Login, Biometrics) and `AppDrawer` (Main Application).
*   **AppDrawer**: Side drawer for easy access to Notice Board, Settings, and Profile.
*   **TabNavigator (Main App)**: Bottom navigation tabs (Dashboard, Messages, Calendar, Notifications).

### Deep Linking Specifications
The app registers URL schemas (`schoolos://`) and universal links (`https://app.myschoolos.com/`) routing directly to screens:

*   **Student Profile**: `schoolos://student/{id}`
*   **Homework Details**: `schoolos://homework/{id}`
*   **Invoice / Fee Receipt**: `schoolos://finance/receipt/{id}`
*   **Support Ticket**: `schoolos://crm/ticket/{id}`
*   **Notice Board**: `schoolos://notices/{id}`

## 3. Local SQLite Database (Offline Storage)
For background local caching, the app utilizes `expo-sqlite`:
*   **Synchronized Tables**: `local_notices`, `local_attendance`, `local_homework`, `local_queue` (unsynced offline updates).
*   **Background sync**: Background task scheduler runs data upload/downloads upon network detection.
