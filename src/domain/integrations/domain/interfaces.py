from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class IPaymentProvider(ABC):
    @abstractmethod
    def process_payment(self, amount: float, currency: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        pass

    @abstractmethod
    def process_refund(self, payment_id: str, amount: float) -> Dict[str, Any]:
        pass


class IIdentityProvider(ABC):
    @abstractmethod
    def authenticate_token(self, token: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def sync_user_groups(self, user_id: str, groups: list) -> bool:
        pass


class INotificationGateway(ABC):
    @abstractmethod
    def send_push_notification(self, recipient_id: str, title: str, body: str, payload: Optional[Dict[str, Any]] = None) -> bool:
        pass


class IEmailService(ABC):
    @abstractmethod
    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        pass


class IMeetService(ABC):
    @abstractmethod
    def create_meeting_room(self, topic: str, start_time: str, duration_minutes: int) -> Dict[str, Any]:
        pass


class ISmsService(ABC):
    @abstractmethod
    def send_sms(self, recipient: str, body: str) -> bool:
        pass


class IWhatsAppService(ABC):
    @abstractmethod
    def send_whatsapp(self, recipient: str, body: str, template_name: Optional[str] = None, variables: Optional[Dict[str, Any]] = None) -> bool:
        pass
