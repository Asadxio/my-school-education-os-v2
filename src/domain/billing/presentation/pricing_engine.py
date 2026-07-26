from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class PricingEngine:
    @staticmethod
    def calculate_pricing(
        base_price: Decimal,
        is_seat_based: bool,
        seat_price: Decimal,
        quantity: int,
        coupon_type: Optional[str] = None,
        coupon_value: Optional[Decimal] = None,
        promo_discount_percentage: Optional[Decimal] = None,
        tax_percentage: Optional[Decimal] = None
    ) -> Dict[str, Decimal]:
        """
        Calculate total price using precise Decimal arithmetic.
        
        Args:
            base_price: Base plan price (monthly/yearly)
            is_seat_based: True if pricing scales by quantity (e.g., student count)
            seat_price: Extra price per seat
            quantity: Number of seats/units subscribed
            coupon_type: Optional 'percentage' or 'flat' discount coupon
            coupon_value: Optional value of coupon discount
            promo_discount_percentage: Optional active percentage discount promotion
            tax_percentage: Optional tax rule percentage (e.g., GST)
            
        Returns:
            Dict containing subtotal, discount, tax, and total.
        """
        # 1. Base Cost Calculation
        subtotal = Decimal(str(base_price))
        if is_seat_based and quantity > 0:
            subtotal += Decimal(str(seat_price)) * Decimal(str(quantity))

        discount = Decimal("0.00")

        # 2. Apply active promotion discount (percentage first)
        if promo_discount_percentage and promo_discount_percentage > 0:
            promo_pct = Decimal(str(promo_discount_percentage)) / Decimal("100")
            discount += subtotal * promo_pct

        # 3. Apply coupon discount (flat/percentage)
        if coupon_type and coupon_value and coupon_value > 0:
            val = Decimal(str(coupon_value))
            if coupon_type.lower() == "percentage":
                discount += (subtotal - discount) * (val / Decimal("100"))
            elif coupon_type.lower() == "flat":
                discount += val

        # Ensure discount does not exceed subtotal
        if discount > subtotal:
            discount = subtotal

        taxable_amount = subtotal - discount
        tax = Decimal("0.00")

        # 4. Apply Tax/GST calculations
        if tax_percentage and tax_percentage > 0:
            tax_rate = Decimal(str(tax_percentage)) / Decimal("100")
            tax = taxable_amount * tax_rate

        total = taxable_amount + tax

        # Round all values to 2 decimal places using ROUND_HALF_UP
        return {
            "subtotal": subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "discount_amount": discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "tax_amount": tax.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "total_amount": total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        }
