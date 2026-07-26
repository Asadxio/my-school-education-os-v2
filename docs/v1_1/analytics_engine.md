# Analytics Engine & Exports Architecture

This document describes the design of the background data aggregation layer, Redis query caching patterns, and multi-format document exporter.

## 1. scheduled Aggregations & Caching Flow

To prevent expensive joins across multiple databases, the dashboard data utilizes pre-calculated tables:

```
[Events/Mutations] ──► [Outbox Table] ──► [Scheduled ETL Workers]
                                                 │
                                                 ▼
[Redis Cache (TTL: 5m)] ◄── [Query API] ◄── [Materialized Metrics Table]
```

### Metrics Schema Table:
```sql
CREATE TABLE crm_dashboard_metrics_agg (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    agg_key VARCHAR(64) NOT NULL,    -- 'mrr', 'attendance_avg', 'fee_collected'
    agg_value NUMERIC(15, 2) NOT NULL,
    calculated_at TIMESTAMPTZ NOT NULL,
    historical_data JSONB             -- Monthly breakdowns for trends
);
```

## 2. Query Performance & Redis Cache Settings

*   **Cache Pattern**: Cache-aside with automatic invalidation triggered by outbox update events (e.g. `FeePaymentLogged`).
*   **Latency SLA**: `<50ms` on dashboard load.
*   **Fallback Cache**: If Redis goes down, queries fall back to direct index reads on database aggregates with cache bypass.

## 3. Multi-Format Export Engine

The export engine generates file assets on demand from dashboard data arrays:

*   **CSV Exporter**: Raw tabular data streaming directly into the response payload.
*   **Excel Exporter**: Multi-tab workbook generation using libraries like openpyxl (for Python backends) or ExcelJS (for web).
*   **PDF Exporter**: Reports rendered through HTML templates converted via headless Chrome/Weasyprint to print-ready PDF format.
