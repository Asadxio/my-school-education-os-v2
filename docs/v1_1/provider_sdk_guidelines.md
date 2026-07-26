# Provider SDK Integration Guidelines

This guide details the coding standards and verification guidelines for developing new integration adapters.

## 1. Naming & Directory Conventions

*   **File Location**: New adapters belong under `src/domain/integrations/infrastructure/adapters/`.
*   **Class Name**: Follow the naming convention `[ProviderName]Adapter` (e.g. `TwilioAdapter`, `StripeAdapter`).
*   **Base Class**: Must inherit from the target domain interface class (e.g. `IPaymentGateway`).

## 2. Standard Code Layout Pattern

```python
class TwilioAdapter(ICommunicationSender):
    def __init__(self, config: dict, secret_resolver: ISecretResolver):
        self.sid = secret_resolver.resolve(config.get("sid_secret_key"))
        self.token = secret_resolver.resolve(config.get("token_secret_key"))
        # Initialize Twilio client dynamically

    def send(self, recipient: str, template_name: str, variables: dict) -> DeliveryLogDTO:
        # Implement sending logic with circuit breaker wrapping
        pass
```

## 3. Mandatory Testing Rules
*   **Mock Network Calls**: All unit tests must mock external HTTP traffic (use responses or httpx MockTransport). Direct network calls during unit testing are forbidden.
*   **Error Mappings**: Map provider-specific exceptions to system exceptions (e.g. `twilio.base.exceptions.TwilioRestException` -> `IntegrationCallFailed`).
