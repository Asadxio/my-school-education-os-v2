# Configurable Dashboard Widget Framework

This document describes the design of the customizable, schema-driven widget system supporting role-based personalization, drag-and-drop sizing, and white-labeling.

## 1. Widget Schema Definition

All dashboards are composed dynamically at runtime from a JSON definition contract:

```json
{
  "dashboardId": "principal_oversight",
  "tenantId": "school_alpha",
  "userId": "usr_9982a",
  "sections": [
    {
      "sectionId": "kpi_overview",
      "columns": 4,
      "widgets": [
        {
          "widgetId": "attendance_gauge",
          "widgetType": "KPI_GAUGE",
          "size": "sm",
          "order": 1,
          "visible": true,
          "config": {
            "title": "Today's Attendance",
            "metricKey": "academics.daily_attendance_pct",
            "colorTheme": "indigo"
          }
        }
      ]
    }
  ]
}
```

## 2. Component Layout Structure

*   **DashboardDefinition**: The root object mapping a user's dashboard configuration and metadata rules.
*   **DashboardSection**: Grids separating groups of widgets (e.g. top banner, KPI row, charts section).
*   **DashboardWidget**: Reusable UI blocks rendering data from specified JSON metrics keys.
*   **WidgetConfiguration**: Key-value parameters customizing color, labels, and update intervals.
*   **WidgetLayout**: Grid parameters controlling width and height multipliers (`x`, `y`, `w`, `h`) for future drag-and-drop support.

## 3. Customization & Versioning
*   **Tenant level**: Admin overrides can set dashboard defaults for entire roles across the tenant database.
*   **User level**: Individual preferences (pinned widgets, hide/show state) are saved in the user configuration database.
*   **Versioning**: Future widgets support version hashes (e.g. `v1`, `v2`) to allow schema migrations without breaking legacy layouts.
