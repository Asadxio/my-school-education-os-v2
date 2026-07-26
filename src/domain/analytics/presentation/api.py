from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from src.domain.analytics.domain.services import AnalyticsService
from src.domain.analytics.infrastructure.repositories import AnalyticsRepository
from src.domain.analytics.presentation.schemas import GenerateReportRequest, GenerateReportResponse
from src.shared.events.outbox import SessionLocal
import uuid
from opentelemetry import trace

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])
tracer = trace.get_tracer("analytics_service")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_service(db: Session = Depends(get_db)) -> AnalyticsService:
    repo = AnalyticsRepository(db)
    return AnalyticsService(repo)

@router.post("/reports", response_model=GenerateReportResponse)
def generate_report(
    req: GenerateReportRequest, 
    service: AnalyticsService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4()))
):
    with tracer.start_as_current_span("generate_report") as span:
        span.set_attribute("correlation_id", x_correlation_id)
        try:
            report = service.trigger_report_generation(
                report_type=req.report_type,
                generated_by=req.generated_by,
                correlation_id=x_correlation_id
            )
            return GenerateReportResponse(
                id=report.id,
                report_type=report.report_type,
                generated_by=report.generated_by,
                s3_key=report.s3_key
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
from src.shared.events.envelope import EventEnvelope
from src.domain.analytics.infrastructure.consumers import AnalyticsEventConsumer

@router.post("/webhooks/events", status_code=202)
async def consume_event(event: EventEnvelope, db: Session = Depends(get_db)):
    with tracer.start_as_current_span("consume_event") as span:
        span.set_attribute("event.type", event.event_type)
        service = get_service(db)
        consumer = AnalyticsEventConsumer(db)
        consumer.process_event(__import__("json").loads(event.json()))
    return {"status": "accepted"}
