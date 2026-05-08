"""Billing endpoints. Designed to work without Stripe (offline test mode)."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.logs import AuditLog
from app.models.payment import Payment, PaymentStatus
from app.models.user import User, UserRole
from app.schemas.billing import CheckoutIn, CheckoutOut, PaymentOut, WebhookIn

router = APIRouter()


PLAN_CATALOG = {
    "premium_monthly": {"amount_cents": 50000, "currency": "JPY", "label": "Premium / month"},
    "premium_yearly": {"amount_cents": 500000, "currency": "JPY", "label": "Premium / year"},
}


@router.post("/checkout", response_model=CheckoutOut, status_code=status.HTTP_201_CREATED)
def checkout(
    payload: CheckoutIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CheckoutOut:
    if payload.plan not in PLAN_CATALOG:
        raise HTTPException(status_code=400, detail="Unknown plan")
    plan = PLAN_CATALOG[payload.plan]

    payment = Payment(
        user_id=user.id,
        plan=payload.plan,
        amount_cents=plan["amount_cents"],
        currency=plan["currency"],
        provider="stripe" if settings.STRIPE_SECRET_KEY else "mock",
        status=PaymentStatus.pending,
    )
    db.add(payment)
    db.flush()

    # In real life we'd create a Stripe Checkout Session. Without keys we return
    # a deterministic URL the frontend can hit to simulate success.
    if settings.STRIPE_SECRET_KEY:
        # Placeholder: real Stripe integration would go here.
        checkout_url = f"https://checkout.stripe.com/c/pay/cs_test_payment_{payment.id}"
        payment.provider_session_id = f"cs_test_{payment.id}"
    else:
        checkout_url = f"/billing/mock-confirm?payment_id={payment.id}"
        payment.provider_session_id = f"mock_{payment.id}"

    db.add(AuditLog(user_id=user.id, action="billing.checkout", target_type="payment", target_id=str(payment.id)))
    db.commit()
    db.refresh(payment)

    return CheckoutOut(
        payment_id=payment.id,
        checkout_url=checkout_url,
        plan=payment.plan,
        amount_cents=payment.amount_cents,
        currency=payment.currency,
    )


@router.get("/history", response_model=List[PaymentOut])
def history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = 50,
    offset: int = 0,
) -> List[PaymentOut]:
    rows = (
        db.query(Payment)
        .filter(Payment.user_id == user.id)
        .order_by(Payment.created_at.desc())
        .offset(offset)
        .limit(min(max(limit, 1), 100))
        .all()
    )
    return [PaymentOut.model_validate(r) for r in rows]


@router.post("/webhook", status_code=200)
def webhook(payload: WebhookIn, db: Session = Depends(get_db)) -> dict:
    """Lightweight webhook. Production code MUST verify the Stripe signature header."""
    payment: Payment | None = None
    if payload.payment_id:
        payment = db.get(Payment, payload.payment_id)
    elif payload.session_id:
        payment = db.query(Payment).filter(Payment.provider_session_id == payload.session_id).first()

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found for webhook")

    if payload.type in ("checkout.session.completed", "payment_intent.succeeded") or payload.status == "succeeded":
        payment.status = PaymentStatus.succeeded
        # Promote user to premium if they aren't admin already.
        owner = db.get(User, payment.user_id)
        if owner and owner.role == UserRole.user:
            owner.role = UserRole.premium
    elif payload.type in ("payment_intent.payment_failed",) or payload.status == "failed":
        payment.status = PaymentStatus.failed
    elif payload.type in ("charge.refunded",) or payload.status == "refunded":
        payment.status = PaymentStatus.refunded

    db.add(AuditLog(user_id=payment.user_id, action="billing.webhook", target_type="payment", target_id=str(payment.id), metadata_json={"type": payload.type, "status": payload.status}))
    db.commit()
    return {"ok": True, "payment_status": payment.status.value}
