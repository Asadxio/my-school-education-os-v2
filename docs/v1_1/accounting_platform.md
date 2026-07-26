# Accounting Platform & Ledger Sync

This document defines the interface and data mappings for double-entry school accounting systems.

## 1. Accounting Integration Interface

```python
class IAccountingSync(ABC):
    @abstractmethod
    def sync_invoice(self, invoice_dto: InvoiceDTO) -> str:
        pass

    @abstractmethod
    def sync_payment_receipt(self, receipt_dto: ReceiptDTO) -> str:
        pass

    @abstractmethod
    def sync_ledger_entries(self, entries: list) -> bool:
        pass
```

## 2. Supported Platforms
*   **Zoho Books**: Primary cloud API integration.
*   **Tally Prime**: File-based XML export adapter.
*   **QuickBooks**: International school accounts sync.
*   **Excel/CSV export**: Legacy fallback format for offline accounting audits.

## 3. Data Mapping & Sync Queues
*   **Ledger Mapping**: Billing codes mapped to corresponding Tally ledger categories (Tuition, Transport, Library).
*   **Outbox Queue**: Financial updates are queued transactional outbox tasks to ensure ledger sync reliability even during accounting API maintenance windows.
