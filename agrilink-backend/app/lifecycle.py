"""Order clean-up rules shared by the API and the background sweep:
cancelling an order, restoring its stock and refunding a payment that was
already taken (sandbox: the payment is marked 'refunded', no real money moves)."""
from datetime import datetime

from sqlalchemy.orm import Session

from . import models
from .auth import utcnow
from .notify import notify

REASON_TEXT = {
    "farmer_declined": "the farmer couldn't fulfil it",
    "farmer_timeout": "the farmer didn't approve it within the time limit",
    "no_driver": "no driver was available in time",
    "payment_timeout": "payment wasn't completed in time",
    "buyer_cancelled": "the buyer cancelled before the farmer approved it",
}


def refund_payment(db: Session, order: models.Order) -> models.Payment | None:
    """Mark the order's paid payment as refunded. Returns it, or None if the
    buyer never paid (nothing to refund)."""
    pay = db.query(models.Payment).filter(
        models.Payment.order_id == order.id, models.Payment.status == "paid").first()
    if pay:
        pay.status = "refunded"
        pay.refunded_at = utcnow()
    return pay


def cancel_order(db: Session, order: models.Order, reason: str) -> bool:
    """Cancel a pending/accepted order, put the stock back and refund any
    payment. The caller commits. Returns True if a refund was issued."""
    order.status = "cancelled"
    order.cancel_reason = reason
    product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
    if product:
        was_sold_out = (product.quantity or 0) <= 0
        product.quantity += order.quantity or 1.0
        # Relist only a listing that went inactive because it SOLD OUT - never one
        # an admin removed for moderation or the farmer unlisted on purpose.
        if not product.active and was_sold_out and not product.admin_removed and product.quantity > 0:
            product.active = True
    refunded = refund_payment(db, order) is not None
    name = product.name if product else "your item"
    why = REASON_TEXT.get(reason, "it couldn't be completed")
    note = (f"You cancelled your order for {name} before the farmer approved it."
            if reason == "buyer_cancelled" else
            f"Your order for {name} was cancelled because {why}.")
    if refunded:
        note += f" R{order.price:.2f} has been marked as refunded (sandbox payment)."
    notify(db, order.buyer_id, "order_update", "Order cancelled", note)
    if reason == "farmer_timeout":
        notify(db, order.farmer_id, "order", "Order cancelled - not approved in time",
               f"The paid order for {name} was cancelled because it wasn't approved within the time limit. "
               "The buyer has been refunded and your stock restored. Approve new orders as soon as they arrive.")
    elif reason != "farmer_declined":
        notify(db, order.farmer_id, "order", "Order cancelled",
               f"The order for {name} was cancelled because {why}. Your stock has been restored.")
    return refunded
