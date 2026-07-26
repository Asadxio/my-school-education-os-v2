from typing import Protocol, Dict, Any

class IWorkflowClient(Protocol):
    def request_approval(self, process_id: str, payload: Dict[str, Any]) -> str:
        ...

class ICommunicationClient(Protocol):
    def send_notification(self, template_id: str, recipient: str, data: Dict[str, Any]) -> None:
        ...

class IAnalyticsClient(Protocol):
    def track_metric(self, metric_name: str, value: float, dimensions: Dict[str, str]) -> None:
        ...

class IAIClient(Protocol):
    def predict(self, model_id: str, features: Dict[str, Any]) -> Dict[str, Any]:
        ...
