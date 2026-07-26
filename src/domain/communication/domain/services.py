from src.domain.communication.domain.models import Message
from src.domain.communication.infrastructure.repositories import CommunicationRepository
import uuid

class CommunicationService:
    def __init__(self, repo: CommunicationRepository):
        self.repo = repo

    def send_message(self, recipient_id: str, channel: str, subject: str, body: str, correlation_id: str) -> Message:
        valid_channels = {"EMAIL", "SMS", "PUSH"}
        if channel not in valid_channels:
            raise ValueError(f"Invalid channel: {channel}. Must be one of {valid_channels}")
            
        message = Message(
            id=str(uuid.uuid4()), 
            recipient_id=recipient_id, 
            channel=channel, 
            subject=subject,
            body=body
        )
        event = message.create_message_sent_event(correlation_id=correlation_id)
        self.repo.save_message(message, event)
        return message
