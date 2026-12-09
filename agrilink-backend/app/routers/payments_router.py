"""
Sandbox payment integration.

Architected the way a real gateway integration works (create checkout ->
gateway processes -> signed callback confirms), but running entirely in
sandbox mode: no live merchant keys, no real card ever charged.

SECURITY: the buyer's client cannot mark a payment as paid. The outcome is
decided by the (server-side) gateway and applied through _apply_gateway_callback,
which requires a signature computed from AGRILINK_GATEWAY_SECRET - a value the
browser never has. This mirrors how Yoco/PayFast post a signed server-to-server
callback. The old /confirm endpoint is kept only for polling the status.

To go live later:
  - Yoco: replace `_run_gateway` with a call to
    https://payments.yoco.com/api/checkouts and move _apply_gateway_callback
    behind POST /payments/webhook, verifying Yoco's real signature there.
  - PayFast: use the ITN flow and validate the ITN signature in that webhook.
Nothing else in this router needs to change.
"""
import hashlib
import hmac
import os
import random
import string
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db
from ..notify import notify
from ..auth import utcnow

router = APIRouter(prefix="/payments", tags=["payments"])

# Sandbox test card: a card whose last four digits are 0002 is always declined,
# so the failed-payment path can be demonstrated on purpose.
DECLINED_TEST_LAST4 = "0002"

# Shared secret the "gateway" signs its callback with. The client never sees it.
GATEWAY_SECRET = os.getenv("AGRILINK_GATEWAY_SECRET") or auth.SECRET_KEY


def _sign(payment_id: str, outcome: str) -> str:
    return hmac.new(GATEWAY_SECRET.encode(), f"{payment_id}:{outcome}".encode(), hashlib.sha256).hexdigest()


def _run_gateway(payment: models.Payment) -> tuple[str, str]:
    """Stand-in for the real gateway. Decides the outcome server-side and
    returns (outcome, signature). In sandbox, the only failure is the test
    card ending 0002."""
    outcome = "failed" if (payment.method == "card" and payment.card_last4 == DECLINED_TEST_LAST4) else "paid"
    return outcome, _sign(payment.id, outcome)


def _apply_gateway_callback(db: Session, payment: models.Payment, outcome: str, signature: str) -> models.Payment:
    """Apply a gateway result, but only if the signature is valid - so a request
    forged by the buyer's browser (which lacks the secret) can't mark a payment
    paid."""
    if not hmac.compare_digest(signature, _sign(payment.id, outcome)):
        raise HTTPException(400, "Invalid gateway signature")
    if payment.status != "pending":
        return payment
    if outcome == "paid":
        payment.status = "paid"
        payment.reference = "SANDBOX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
        order = db.query(models.Order).filter(models.Order.id == payment.order_id).first()
        if order:
            order.paid_at = utcnow()  # start the 15-minute farmer response clock
            product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
            pname = product.name if product else "your item"
            buyer = db.query(models.User).filter(models.User.id == order.buyer_id).first()
            bname = buyer.name if buyer else "A buyer"
            notify(db, order.farmer_id, "order", "New order to approve",
                   f"{bname} ordered {order.quantity:g} × {pname} (R{order.price:.2f}). Payment received.")
            notify(db, order.buyer_id, "order_update", "Payment received",
                   f"R{order.price:.2f} paid for {pname}. Waiting for the farmer to approve.")
    else:
        payment.status = "failed"
    return payment


@router.post("/checkout", response_model=schemas.PaymentOut)
def create_checkout(
    payload: schemas.PaymentCreate,
    user: models.User = Depends(auth.require_role("buyer")),
    db: Session = Depends(get_db),
):
    order = db.query(models.Order).filter(models.Order.id == payload.order_id, models.Order.buyer_id == user.id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status != "pending":
        raise HTTPException(400, f"This order is '{order.status}' and can no longer be paid for")
    existing = db.query(models.Payment).filter(models.Payment.order_id == order.id, models.Payment.status == "paid").first()
    if existing:
        raise HTTPException(400, "Order already paid")
    if payload.method == "card" and not payload.card_last4:
        raise HTTPException(400, "Enter your card details to pay by card")

    # a retry after a failed/abandoned attempt replaces the old unpaid attempt
    db.query(models.Payment).filter(models.Payment.order_id == order.id, models.Payment.status.in_(["pending", "failed"])).delete()
    payment = models.Payment(order_id=order.id, amount=order.price, method=payload.method, status="pending",
                             card_last4=payload.card_last4, card_brand=payload.card_brand)
    db.add(payment)
    db.flush()

    # The gateway (server-side) decides the outcome and signs it; the signed
    # callback is what actually transitions the payment. The buyer's browser
    # is never in a position to declare its own payment successful.
    outcome, signature = _run_gateway(payment)
    _apply_gateway_callback(db, payment, outcome, signature)
    db.commit()
    db.refresh(payment)
    if payment.status == "failed":
        raise HTTPException(402, "Card declined (sandbox test card ending 0002). Try a different card.")
    return payment


@router.post("/{payment_id}/confirm", response_model=schemas.PaymentOut)
def confirm_payment(
    payment_id: str,
    user: models.User = Depends(auth.require_role("buyer")),
    db: Session = Depends(get_db),
):
    """Poll a payment's status. (Kept for the existing client flow.) The
    payment outcome is decided by the gateway at checkout - this endpoint no
    longer transitions anything, so a buyer can't use it to self-confirm."""
    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(404, "Payment not found")
    order = db.query(models.Order).filter(models.Order.id == payment.order_id, models.Order.buyer_id == user.id).first()
    if not order:
        raise HTTPException(404, "Payment not found")   # not this buyer's payment
    if payment.status == "failed":
        raise HTTPException(402, "Card declined (sandbox test card ending 0002). Try a different card.")
    return payment


@router.get("/order/{order_id}", response_model=schemas.PaymentOut)
def payment_for_order(order_id: str, user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order or (user.id not in (order.buyer_id, order.farmer_id) and user.role != "admin"):
        raise HTTPException(404, "No payment found for this order")   # not yours to see
    payment = db.query(models.Payment).filter(models.Payment.order_id == order_id).order_by(models.Payment.created_at.desc()).first()
    if not payment:
        raise HTTPException(404, "No payment found for this order")
    return payment


@router.get("/mine")
def my_payment_history(user: models.User = Depends(auth.require_role("buyer")), db: Session = Depends(get_db)):
    """The signed-in buyer's payment history, newest first."""
    rows = (
        db.query(models.Payment, models.Order)
        .join(models.Order, models.Payment.order_id == models.Order.id)
        .filter(models.Order.buyer_id == user.id)
        .order_by(models.Payment.created_at.desc())
        .all()
    )
    out = []
    for pay, order in rows:
        product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
        out.append({
            "id": pay.id, "order_id": order.id, "amount": pay.amount, "method": pay.method,
            "status": pay.status, "reference": pay.reference,
            "card_last4": pay.card_last4, "card_brand": pay.card_brand,
            "product_name": product.name if product else None,
            "created_at": pay.created_at.isoformat() if pay.created_at else None,
            "refunded_at": pay.refunded_at.isoformat() if pay.refunded_at else None,
        })
    return out
