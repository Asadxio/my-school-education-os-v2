# Mobile Performance targets & Benchmarks

This document defines performance SLA targets and optimization parameters for the mobile client applications.

## 1. Performance Target Matrix

To ensure responsive layouts, the app must satisfy these constraints under test:

| Performance indicator | SLA Target | Optimization Strategy |
|---|---|---|
| **App Cold Start** | `<1.8s` | Minimize startup imports, lazy-load router screens. |
| **App Warm Start** | `<0.5s` | Cache session tokens locally. |
| **Dashboard Render** | `<50ms` | Retrieve cached Redis aggregates. |
| **Offline Sync Time** | `<3.0s` | Sync delta changes; throttle large attachment uploads. |
| **Push Delivery** | `<2.5s` | Direct key integration with Firebase Cloud Messaging (FCM). |
| **Memory footprint** | `<180MB` | Optimize image resolutions, garbage collect unmounted views.|

## 2. Optimization Playbook

*   **Image Compression**: Strips metadata and scales image dimension ratio to fit target viewport.
*   **Virtual Lists**: Enforce `FlatList` with `windowSize={5}` and `initialNumToRender={10}` to prevent memory bottlenecks.
*   **Bundle Sizing**: Enable Proguard shrink filters and code splitting inside compilation tasks.
