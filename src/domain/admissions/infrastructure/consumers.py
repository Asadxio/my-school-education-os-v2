import logging
from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope

logger = logging.getLogger(__name__)

class AdmissionsEventConsumer(EventConsumer):
    def __init__(self, session, admissions_service):
        super().__init__(session)
        self.admissions_service = admissions_service

    def handle(self, event: EventEnvelope):
        if event.event_type == "LeadCreated":
            # Convert a CRM Lead into an Admission Application
            first_name = event.payload.get("first_name", "Unknown")
            last_name = event.payload.get("last_name", "Unknown")
            event.payload.get("email", "")
            event.payload.get("lead_id", "")
            
            logger.info(f"Admissions consuming LeadCreated for {first_name} {last_name}")
            self.admissions_service.handle_lead_created(event)
        else:
            logger.debug(f"Admissions ignoring event {event.event_type}")
