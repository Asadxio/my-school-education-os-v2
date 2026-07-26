from decimal import Decimal
from src.shared.core.base import EnterpriseBaseModel

class Money(EnterpriseBaseModel):
    """Value object representing money."""
    amount: Decimal
    currency: str = "USD"
    
    def __add__(self, other: 'Money') -> 'Money':
        if self.currency != other.currency:
            raise ValueError("Cannot add money with different currencies")
        return Money(amount=self.amount + other.amount, currency=self.currency)
