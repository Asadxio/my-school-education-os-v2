# Mobile Accessibility (a11y) & RTL Verification

This document specifies the accessibility criteria and localization configurations for **My School Education OS**.

## 1. Accessibility Implementation Standards

We follow WCAG 2.1 AA guidelines for all mobile applications:

*   **Accessible Labels**: Buttons must define explicit `accessibilityLabel` parameters for screen readers (e.g. `accessibilityLabel="Submit homework assignment"`).
*   **Dynamic Font Scaling**: Text elements use scale-responsive sizing (`fontSize: PixelRatio.getFontScale() * 14`).
*   **Contrast Ratio**: Verify color pairings meet the minimum `4.5:1` contrast ratio.
*   **Touch Targets**: Minimum clickable container size of `44dp x 44dp`.
*   **Keyboard Navigation**: Tab indices are mapped for web forms and keyboard entry loops.

## 2. Right-to-Left (RTL) & Language Support

The application is localized across five languages:

*   **L1**: English (LTR)
*   **L2**: Hindi (LTR)
*   **L3**: Kannada (LTR)
*   **L4**: Urdu (RTL)
*   **L5**: Arabic (RTL)

### RTL Layout Handling
When an RTL language is selected (Urdu, Arabic):
1.  React Native's `I18nManager.forceRTL(true)` is executed.
2.  Navigation layouts and flex direction align to right-to-left layout rules automatically.
3.  Icon orientations are mirrored (e.g. forward arrow mirrors to back arrow).
