# Mobile Design System & UI Components

This document outlines the design system tokens and reusable React Native components built for **My School Education OS**.

## 1. UI Style Tokens

*   **Colors**: Primary theme defaults to Indigo (`#4F46E5`), Success to Emerald (`#10B981`), Warning to Amber (`#F59E0B`), and Error to Rose (`#F43F5E`).
*   **Typography**: Font families use native system font pairings (San Francisco for iOS, Roboto for Android). Scale ranges: Small (`12px`), Regular (`14px`), Medium (`16px`), H2 (`20px`), H1 (`24px`).
*   **Touch Targets**: Buttons and interactive controls enforce a minimum size of `44px` to comply with touch target guidelines.

## 2. Reusable Component Reference

*   **KPITile**: Quick metrics view showing value, label, and positive/negative trends.
*   **ChartCard**: SVG-based bar or line chart rendering with scroll indicators.
*   **SkeletonLoader**: Animated grey gradients showing loading layouts for offline delays.
*   **BottomSheet**: Swipeable drawer popping up from screen bottom for quick filters or details.
*   **EmptyState**: Illustrative placeholders for empty logs (e.g. "No Overdue Books").
*   **ErrorView**: Simple cards with reload actions when API calls fail.
