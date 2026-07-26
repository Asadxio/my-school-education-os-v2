# Customer Health Scoring Engine Documentation

This document describes the design and components of the Customer Health Scoring Engine.

## 1. Architecture Overview

Rather than relying on hardcoded rules, the Health Scoring Engine uses a dynamic, weight-based rules evaluator.

```
       [Rules Database] (HealthRuleDB)
               │
               ▼
   [Score Engine] (HealthScoreEngine) ◄── [Domain Events]
               │
               ▼
 [Rule Evaluator] (HealthRuleEvaluator) ──► [Weighted Final Score]
```

## 2. Rules Database (HealthRuleDB)

All rules and their relative weights are persisted in the database, allowing administrators to tune the scoring parameters without code modifications.

```sql
CREATE TABLE crm_health_rules (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    rule_name VARCHAR(64) NOT NULL,
    metric_key VARCHAR(64) NOT NULL,    -- 'attendance', 'dues', 'fines'
    condition_operator VARCHAR(16) NOT NULL, -- '>', '<', '=='
    condition_value FLOAT NOT NULL,
    score_impact FLOAT NOT NULL,        -- Positive or negative value
    weight FLOAT DEFAULT 1.0
);
```

## 3. Score Engine (HealthScoreEngine)

The scoring engine evaluates the current metrics against the active rules list:

1. **Fetch Metrics**: Reads the materialized metrics from `crm_customer360_metrics` (attendance, overdue library loans, outstanding financial dues, onboarding progress).
2. **Apply Rules**: The `HealthRuleEvaluator` validates each condition.
3. **Weight Summation**: Calculates the final score on a scale of `0` to `100`:
   \[
   \text{Score} = 100 + \sum (\text{impact}_i \times \text{weight}_i)
   \], bounded between `0` and `100`.

## 4. Health Classification Ranges

| Score Range | Category | Action |
|---|---|---|
| **80 - 100** | Green (Excellent) | Healthy school; eligible for upsell. |
| **50 - 79** | Yellow (Average) | Under review; minor issues in dues or attendance. |
| **0 - 49** | Red (At Risk) | At risk of churn; manager alerted automatically. |
