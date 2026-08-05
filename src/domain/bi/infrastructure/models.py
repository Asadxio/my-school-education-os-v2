"""
Phase 3.3 — Milestone 16: Business Intelligence (BI), Data Warehouse & Executive Reporting Engine
Infrastructure Domain Models

Table Disambiguation & RLS:
  - All models inherit from BaseEntity (id, tenant_id, created_at, updated_at, is_deleted, version, etc.)
  - Mapped to isolated `bi_*_v2` database schemas to prevent declarative base collisions
  - Class names explicitly prefixed with BI* or Fact* to avoid mapper collisions with legacy domain models.
"""

import enum
from datetime import datetime, UTC
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON, Enum as SQLEnum, ForeignKey
)

from src.shared.repository import BaseEntity


# ── ENUMS ──────────────────────────────────────────────────────────────────────

class RefreshStrategy(str, enum.Enum):
    FULL = "FULL"
    INCREMENTAL = "INCREMENTAL"
    REAL_TIME = "REAL_TIME"
    MANUAL = "MANUAL"


class ExportStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"


class ReportSharingLevel(str, enum.Enum):
    PRIVATE = "PRIVATE"
    DEPARTMENT = "DEPARTMENT"
    SCHOOL = "SCHOOL"
    ORGANIZATION = "ORGANIZATION"
    PUBLIC_LINK = "PUBLIC_LINK"
    PASSWORD_PROTECTED = "PASSWORD_PROTECTED"


class BenchmarkPeriod(str, enum.Enum):
    PREVIOUS_DAY = "PREVIOUS_DAY"
    PREVIOUS_WEEK = "PREVIOUS_WEEK"
    PREVIOUS_MONTH = "PREVIOUS_MONTH"
    PREVIOUS_YEAR = "PREVIOUS_YEAR"
    BUDGET = "BUDGET"
    TARGET = "TARGET"
    ORG_AVERAGE = "ORG_AVERAGE"


# ── WAREHOUSE & STAR SCHEMA FACT TABLES ───────────────────────────────────────

class BITimeDimensionDB(BaseEntity):
    __tablename__ = "bi_time_dimensions_v2"

    date_key = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    year = Column(Integer, nullable=False)
    academic_year = Column(String(20), nullable=False)
    quarter = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    month_name = Column(String(20), nullable=False)
    week = Column(Integer, nullable=False)
    day = Column(Integer, nullable=False)
    day_name = Column(String(20), nullable=False)
    is_holiday = Column(Boolean, default=False)
    is_working_day = Column(Boolean, default=True)
    is_exam_period = Column(Boolean, default=False)


class BIDataSourceDB(BaseEntity):
    __tablename__ = "bi_data_sources_v2"

    domain_name = Column(String(100), nullable=False, index=True)
    event_topic = Column(String(100), nullable=False)
    status = Column(String(50), default="ACTIVE")


class BIWarehouseTableDB(BaseEntity):
    __tablename__ = "bi_warehouse_tables_v2"

    table_name = Column(String(100), nullable=False, index=True)
    table_type = Column(String(50), default="FACT")  # FACT or DIMENSION
    description = Column(Text, nullable=True)


class BIWarehouseSnapshotDB(BaseEntity):
    __tablename__ = "bi_warehouse_snapshots_v2"

    snapshot_name = Column(String(255), nullable=False)
    snapshot_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))
    records_count = Column(Integer, default=0)
    data_hash = Column(String(64), nullable=False)


class BIDimensionDB(BaseEntity):
    __tablename__ = "bi_dimensions_v2"

    dimension_name = Column(String(100), nullable=False, index=True)
    entity_id = Column(String(36), nullable=False)
    attribute_name = Column(String(100), nullable=False)
    attribute_value = Column(String(255), nullable=False)
    scd_version = Column(Integer, default=1)  # SCD Type 2 versioning


class BIFactTableDB(BaseEntity):
    __tablename__ = "bi_fact_tables_v2"

    fact_type = Column(String(100), nullable=False, index=True)
    date_key = Column(String(10), nullable=False, index=True)
    metric_value = Column(Float, default=0.0)
    dimensions_json = Column(JSON, nullable=True)


# ── STAR SCHEMA STAR FACT TABLES ──────────────────────────────────────────────

class FactAttendanceDB(BaseEntity):
    __tablename__ = "bi_fact_attendance_v2"

    date_key = Column(String(10), nullable=False, index=True)
    student_id = Column(String(36), nullable=False, index=True)
    class_id = Column(String(36), nullable=True)
    status = Column(String(50), nullable=False)  # PRESENT, ABSENT, LATE
    attendance_pct = Column(Float, default=100.0)


class FactFeesDB(BaseEntity):
    __tablename__ = "bi_fact_fees_v2"

    date_key = Column(String(10), nullable=False, index=True)
    student_id = Column(String(36), nullable=False, index=True)
    fee_type = Column(String(100), nullable=False)
    amount_paid = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)


class FactAdmissionsDB(BaseEntity):
    __tablename__ = "bi_fact_admissions_v2"

    date_key = Column(String(10), nullable=False, index=True)
    lead_id = Column(String(36), nullable=False)
    stage = Column(String(100), nullable=False)
    conversion_time_days = Column(Float, default=0.0)


class FactPayrollDB(BaseEntity):
    __tablename__ = "bi_fact_payroll_v2"

    date_key = Column(String(10), nullable=False, index=True)
    employee_id = Column(String(36), nullable=False, index=True)
    department_id = Column(String(36), nullable=True)
    gross_salary = Column(Float, default=0.0)
    net_salary = Column(Float, default=0.0)


class FactInventoryDB(BaseEntity):
    __tablename__ = "bi_fact_inventory_v2"

    date_key = Column(String(10), nullable=False, index=True)
    item_id = Column(String(36), nullable=False, index=True)
    warehouse_id = Column(String(36), nullable=True)
    stock_value = Column(Float, default=0.0)


class FactLearningDB(BaseEntity):
    __tablename__ = "bi_fact_learning_v2"

    date_key = Column(String(10), nullable=False, index=True)
    student_id = Column(String(36), nullable=False, index=True)
    course_id = Column(String(36), nullable=False)
    completion_pct = Column(Float, default=0.0)


class FactTransportDB(BaseEntity):
    __tablename__ = "bi_fact_transport_v2"

    date_key = Column(String(10), nullable=False, index=True)
    route_id = Column(String(36), nullable=False)
    vehicle_id = Column(String(36), nullable=False)
    fuel_cost = Column(Float, default=0.0)


class FactHostelDB(BaseEntity):
    __tablename__ = "bi_fact_hostel_v2"

    date_key = Column(String(10), nullable=False, index=True)
    hostel_id = Column(String(36), nullable=False)
    room_id = Column(String(36), nullable=False)
    occupancy_rate = Column(Float, default=100.0)


class FactLibraryDB(BaseEntity):
    __tablename__ = "bi_fact_library_v2"

    date_key = Column(String(10), nullable=False, index=True)
    book_id = Column(String(36), nullable=False)
    issue_count = Column(Integer, default=1)


# ── SEMANTIC METRICS, KPIS & DASHBOARDS ───────────────────────────────────────

class BIMetricDefinitionDB(BaseEntity):
    __tablename__ = "bi_metric_definitions_v2"

    metric_key = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    formula = Column(Text, nullable=False)
    unit = Column(String(50), default="PERCENTAGE")
    active_version = Column(Integer, default=1)


class BIMetricVersionDB(BaseEntity):
    __tablename__ = "bi_metric_versions_v2"

    metric_id = Column(String(36), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    formula = Column(Text, nullable=False)
    changelog = Column(Text, nullable=True)


class BIKPIDefinitionDB(BaseEntity):
    __tablename__ = "bi_kpi_definitions_v2"

    kpi_key = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    metric_key = Column(String(100), nullable=False)
    target_value = Column(Float, default=100.0)
    warning_threshold = Column(Float, default=75.0)


class BIKPIFormulaVersionDB(BaseEntity):
    __tablename__ = "bi_kpi_formula_versions_v2"

    kpi_id = Column(String(36), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    formula = Column(Text, nullable=False)


class BIKPIValueDB(BaseEntity):
    __tablename__ = "bi_kpi_values_v2"

    kpi_id = Column(String(36), nullable=False, index=True)
    evaluated_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))
    actual_value = Column(Float, default=0.0)
    target_value = Column(Float, default=100.0)
    status = Column(String(50), default="ON_TRACK")


class BIDashboardDB(BaseEntity):
    __tablename__ = "bi_dashboards_v2"

    dashboard_key = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    role_type = Column(String(100), default="EXECUTIVE")  # EXECUTIVE, PRINCIPAL, TEACHER, FINANCE, etc.
    active_version = Column(Integer, default=1)
    designer_json = Column(JSON, nullable=True)  # layout, widget_position, widget_size, theme


class BIDashboardVersionDB(BaseEntity):
    __tablename__ = "bi_dashboard_versions_v2"

    dashboard_id = Column(String(36), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    designer_json = Column(JSON, nullable=False)
    is_published = Column(Boolean, default=True)


class BIDashboardWidgetDB(BaseEntity):
    __tablename__ = "bi_dashboard_widgets_v2"

    dashboard_id = Column(String(36), nullable=False, index=True)
    widget_type = Column(String(100), nullable=False)
    metric_key = Column(String(100), nullable=False)
    layout_config = Column(JSON, nullable=True)


class BIDashboardSnapshotDB(BaseEntity):
    __tablename__ = "bi_dashboard_snapshots_v2"

    dashboard_id = Column(String(36), nullable=False, index=True)
    snapshot_data = Column(JSON, nullable=False)
    snapshot_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))


# ── REPORTS, EXPORTS & SCHEDULES ──────────────────────────────────────────────

class BIReportDefinitionDB(BaseEntity):
    __tablename__ = "bi_report_definitions_v2"

    report_key = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    sharing_level = Column(SQLEnum(ReportSharingLevel), default=ReportSharingLevel.PRIVATE)
    active_version = Column(Integer, default=1)
    designer_json = Column(JSON, nullable=True)  # columns, filters, aggregations, grouping, sorting


class BIReportVersionDB(BaseEntity):
    __tablename__ = "bi_report_versions_v2"

    report_id = Column(String(36), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    designer_json = Column(JSON, nullable=False)


class BIReportExecutionDB(BaseEntity):
    __tablename__ = "bi_report_executions_v2"

    report_id = Column(String(36), nullable=False, index=True)
    executed_by = Column(String(36), nullable=False)
    execution_time_ms = Column(Float, default=0.0)
    output_rows_count = Column(Integer, default=0)


class BIReportScheduleDB(BaseEntity):
    __tablename__ = "bi_report_schedules_v2"

    report_id = Column(String(36), nullable=False, index=True)
    cron_expression = Column(String(100), nullable=False)  # Daily, Weekly, Monthly, Cron
    recipient_email = Column(String(255), nullable=False)


class BIExportJobDB(BaseEntity):
    __tablename__ = "bi_export_jobs_v2"

    report_id = Column(String(36), nullable=False, index=True)
    export_format = Column(String(50), default="PDF")  # PDF, EXCEL, CSV
    status = Column(SQLEnum(ExportStatus), default=ExportStatus.COMPLETED)
    file_path = Column(String(500), nullable=True)


class BIExportQueueDB(BaseEntity):
    __tablename__ = "bi_export_queue_v2"

    export_job_id = Column(String(36), nullable=False, index=True)
    status = Column(SQLEnum(ExportStatus), default=ExportStatus.PENDING)
    retry_count = Column(Integer, default=0)


class BIChartDB(BaseEntity):
    __tablename__ = "bi_charts_v2"

    chart_type = Column(String(100), nullable=False)
    title = Column(String(255), nullable=False)
    config_json = Column(JSON, nullable=True)


class BIFilterDB(BaseEntity):
    __tablename__ = "bi_filters_v2"

    filter_name = Column(String(100), nullable=False)
    filter_expression = Column(Text, nullable=False)


class BIBookmarkDB(BaseEntity):
    __tablename__ = "bi_bookmarks_v2"

    user_id = Column(String(36), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    view_state_json = Column(JSON, nullable=False)


# ── ALERTS, FORECASTS & DATA LINEAGE ──────────────────────────────────────────

class BIAlertRuleDB(BaseEntity):
    __tablename__ = "bi_alert_rules_v2"

    rule_name = Column(String(255), nullable=False)
    metric_key = Column(String(100), nullable=False)
    threshold_value = Column(Float, default=0.0)
    comparison_operator = Column(String(20), default="<")


class BIAlertHistoryDB(BaseEntity):
    __tablename__ = "bi_alert_history_v2"

    rule_id = Column(String(36), nullable=False, index=True)
    actual_value = Column(Float, default=0.0)
    message = Column(Text, nullable=False)
    triggered_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))


class BIForecastDB(BaseEntity):
    __tablename__ = "bi_forecasts_v2"

    forecast_type = Column(String(100), nullable=False, index=True)  # ADMISSIONS, REVENUE, ATTENDANCE, etc.
    horizon_months = Column(Integer, default=6)
    forecast_json = Column(JSON, nullable=False)


class BIForecastModelConfigDB(BaseEntity):
    __tablename__ = "bi_forecast_configs_v2"

    model_name = Column(String(100), nullable=False)
    parameters_json = Column(JSON, nullable=True)


class BITrendDB(BaseEntity):
    __tablename__ = "bi_trends_v2"

    metric_key = Column(String(100), nullable=False, index=True)
    trend_direction = Column(String(50), default="UPWARD")
    growth_rate_pct = Column(Float, default=0.0)


class BIDataLineageDB(BaseEntity):
    __tablename__ = "bi_data_lineage_v2"

    metric_key = Column(String(100), nullable=False, index=True)
    source_table = Column(String(100), nullable=False)
    warehouse_table = Column(String(100), nullable=False)
    last_refresh_job_id = Column(String(36), nullable=True)


class BIDataFreshnessDB(BaseEntity):
    __tablename__ = "bi_data_freshness_v2"

    table_name = Column(String(100), nullable=False, index=True)
    last_refresh = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))
    refresh_duration_ms = Column(Float, default=0.0)
    processed_events_count = Column(Integer, default=0)


# ── QUERY CACHE, DATA QUALITY & AUDIT ─────────────────────────────────────────

class BIQueryCacheDB(BaseEntity):
    __tablename__ = "bi_query_cache_v2"

    cache_key = Column(String(128), nullable=False, index=True)
    cached_result_json = Column(JSON, nullable=False)
    expires_at = Column(DateTime, nullable=False)


class BIRefreshJobDB(BaseEntity):
    __tablename__ = "bi_refresh_jobs_v2"

    refresh_strategy = Column(SQLEnum(RefreshStrategy), default=RefreshStrategy.INCREMENTAL)
    status = Column(String(50), default="COMPLETED")
    processed_records = Column(Integer, default=0)
    duration_ms = Column(Float, default=0.0)


class BIWarehouseReplayLogDB(BaseEntity):
    __tablename__ = "bi_warehouse_replay_logs_v2"

    replayed_by = Column(String(36), nullable=False)
    events_replayed_count = Column(Integer, default=0)
    idempotency_key = Column(String(100), nullable=False, unique=True)


class BIDataQualityRuleDB(BaseEntity):
    __tablename__ = "bi_data_quality_rules_v2"

    rule_name = Column(String(255), nullable=False)
    target_table = Column(String(100), nullable=False)
    assertion_type = Column(String(100), nullable=False)  # NO_MISSING, NO_DUPLICATES, NO_NEGATIVES


class BIDataQualityResultDB(BaseEntity):
    __tablename__ = "bi_data_quality_results_v2"

    rule_id = Column(String(36), nullable=False, index=True)
    passed = Column(Boolean, default=True)
    anomalies_count = Column(Integer, default=0)


class BIDataQualityAuditDB(BaseEntity):
    __tablename__ = "bi_data_quality_audits_v2"

    anomalies_summary = Column(Text, nullable=False)
    audit_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))


class BIWarehouseAuditDB(BaseEntity):
    __tablename__ = "bi_warehouse_audits_v2"

    action = Column(String(100), nullable=False, index=True)
    performed_by = Column(String(36), nullable=False)
    details = Column(JSON, nullable=True)


class BISettingsDB(BaseEntity):
    __tablename__ = "bi_settings_v2"

    cache_ttl_seconds = Column(Integer, default=300)
    auto_refresh_interval_minutes = Column(Integer, default=60)


class BIMaterializedViewDB(BaseEntity):
    __tablename__ = "bi_materialized_views_v2"

    view_name = Column(String(100), nullable=False, index=True)
    definition_sql = Column(Text, nullable=False)


class BIPivotTableDB(BaseEntity):
    __tablename__ = "bi_pivot_tables_v2"

    pivot_name = Column(String(100), nullable=False)
    row_dimensions = Column(JSON, nullable=False)
    column_dimensions = Column(JSON, nullable=False)
    measures = Column(JSON, nullable=False)


class BIScheduledExportDB(BaseEntity):
    __tablename__ = "bi_scheduled_exports_v2"

    report_id = Column(String(36), nullable=False, index=True)
    export_format = Column(String(50), default="PDF")
    cron_schedule = Column(String(100), nullable=False)


class BIExecutiveInsightDB(BaseEntity):
    __tablename__ = "bi_executive_insights_v2"

    insight_type = Column(String(100), nullable=False)
    summary_text = Column(Text, nullable=False)
    risk_level = Column(String(50), default="LOW")


class BIAnalyticsSummaryDB(BaseEntity):
    __tablename__ = "bi_analytics_summaries_v2"

    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, default=0.0)


class BIWarehouseDashboardSummaryDB(BaseEntity):
    __tablename__ = "bi_dashboard_summaries_v2"

    total_dashboards = Column(Integer, default=0)
    total_reports = Column(Integer, default=0)
    total_warehouse_records = Column(Integer, default=0)


class BIDepartmentKPIComparisonDB(BaseEntity):
    __tablename__ = "bi_department_comparisons_v2"

    department_name = Column(String(100), nullable=False)
    kpi_score = Column(Float, default=100.0)
    yoy_growth_pct = Column(Float, default=5.0)


class BIAlertRecipientDB(BaseEntity):
    __tablename__ = "bi_alert_recipients_v2"

    rule_id = Column(String(36), nullable=False, index=True)
    recipient_email = Column(String(255), nullable=False)
