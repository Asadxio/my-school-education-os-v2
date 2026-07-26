from src.domain.analytics.domain.models import Report
from src.domain.analytics.infrastructure.repositories import AnalyticsRepository
import uuid

class AnalyticsService:
    def __init__(self, repo: AnalyticsRepository):
        self.repo = repo

    def trigger_report_generation(self, report_type: str, generated_by: str, correlation_id: str) -> Report:
        valid_reports = {"ENROLLMENT_STATS", "FINANCE_SUMMARY", "ATTENDANCE_METRICS"}
        if report_type not in valid_reports:
            raise ValueError(f"Invalid report type: {report_type}. Must be one of {valid_reports}")
            
        s3_key = f"reports/{report_type.lower()}/{uuid.uuid4()}.csv"
        
        report = Report(
            id=str(uuid.uuid4()), 
            report_type=report_type, 
            generated_by=generated_by, 
            s3_key=s3_key
        )
        event = report.create_report_generated_event(correlation_id=correlation_id)
        self.repo.save_report(report, event)
        return report
