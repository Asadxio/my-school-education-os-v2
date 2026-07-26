# Communication Platform & Dispatch Engine

This document defines the interface structures, campaign delivery queues, and bounce tracking for outbound communication channels.

## 1. Unified Dispatch Interface

The communication platform exposes a single interface for message distribution:

```python
class ICommunicationSender(ABC):
    @abstractmethod
    def send(self, recipient: str, template_name: str, variables: dict) -> DeliveryLogDTO:
        pass

    @abstractmethod
    def get_delivery_status(self, message_id: str) -> str:
        pass
```

## 2. Dispatch Channels & Adapters

*   **Email**: SendGrid / Amazon SES.
*   **SMS**: Twilio / MessageBird.
*   **WhatsApp Business**: Meta API for automated attendance/fee notifications.
*   **Push Notifications**: Firebase Cloud Messaging (FCM) / Apple APNs.
*   **Chat Ops**: Slack / Teams webhook adapters.

## 3. Rate Limiting & Bounce Tracking

*   **Rate Limiter**: SMS and WhatsApp adapters throttle output to 20 messages/sec to prevent provider rate-limit blocks.
*   **Delivery Queue**: Outbox messages are stored in Kafka queues, ensuring delivery persistence even during provider outages.
*   **Bounce Tracking**: Webhooks receive delivery reports (delivered, opened, bounced). Stale or bouncing emails are flagged in the contact logs database.
