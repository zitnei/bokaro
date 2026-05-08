"""Billing schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.payment import PaymentStatus


class CheckoutIn(BaseModel):
    plan: str = Field(default="premium_monthly", max_length=50)


class CheckoutOut(BaseModel):
    payment_id: int
    checkout_url: str
    plan: str
    amount_cents: int
    currency: str


class PaymentOut(BaseModel):
    id: int
    user_id: int
    plan: str
    amount_cents: int
    currency: str
    provider: str
    provider_session_id: Optional[str]
    status: PaymentStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WebhookIn(BaseModel):
    """Stripe-like webhook envelope. Fields are loose because we accept untrusted input."""

    type: str
    session_id: Optional[str] = None
    payment_id: Optional[int] = None
    status: Optional[str] = None
