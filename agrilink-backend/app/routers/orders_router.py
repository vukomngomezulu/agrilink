import os
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from .. import models, schemas, auth, engine, scheduler
from ..auth import utcnow
from ..lifecycle import cancel_order as cancel_and_refund
from ..notify import notify
from ..database import get_db

router = APIRouter(prefix="/orders", tags=["orders"])

# How many still-pending (placed but not yet approved) orders one buyer may
# hold at once. Stops a buyer from reserving - and hiding - unlimited stock
# without ever paying. Override with AGRILINK_MAX_PENDING_ORDERS.
MAX_PENDING_PER_BUYER = int(os.getenv("AGRILINK_MAX_PENDING_ORDERS", 8))
# How long after delivery a buyer may ask for a return (then an admin reviews it).
RETURN_WINDOW_HOURS = int(os.getenv("AGRILINK_RETURN_WINDOW_HOURS", 48))

# Order lifecycle:
#   pending   buyer placed it, waiting for the farmer to approve
#   accepted  farmer approved - now visible to drivers in the delivery queue
#   transit   a driver has picked it up
#   delivered driver marked it delivered
#   cancelled farmer declined, no driver came in time, or payment never completed
#             (stock restored, and any payment already taken is refunded)
#   return_requested  buyer asked to return a delivered order (admin reviews it)
#   returned  an admin approved the return and the payment was refunded
# A farmer only sees - and can only approve - orders the buyer has PAID for.
# Time limits live in scheduler.py: 15 min to pay, then 15 min for the farmer to
# approve, then 15 min for a driver to claim - each with reminders - or the order
# is cancelled and the buyer refunded.


def _iso_z(dt):
    return dt.replace(microsecond=0).isoformat() + "Z" if dt else None


def _payment_status(db: Session, order_id: str) -> str:
    pay = db.query(models.Payment).filter(models.Payment.order_id == order_id) \
        .order_by(models.Payment.created_at.desc()).first()
    return pay.status if pay else "unpaid"


def _order_out(db: Session, o: models.Order) -> dict:
    eta = engine.live_eta(o)
    pay_status = _payment_status(db, o.id)
    cd = scheduler.countdown(db, o, paid=(pay_status == "paid"))
    product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
    buyer = db.query(models.User).filter(models.User.id == o.buyer_id).first()
    farmer = db.query(models.User).filter(models.User.id == o.farmer_id).first()
    driver = db.query(models.User).filter(models.User.id == o.transport_id).first() if o.transport_id else None
    return {
        **{c.name: getattr(o, c.name) for c in o.__table__.columns},
        "product_name": product.name if product else None,
        "category": product.category if product else None,
        # Photo by URL (thumbnail), not inlined base64: keeps the order list light.
        "image_base64": (product.image_data if (product and not product.image_path and not product.image_hidden) else None),
        "image_url": (f"/products/{product.id}/image?thumb=1&v={int(product.image_updated_at.timestamp()) if product.image_updated_at else 0}" if product and (product.image_path or product.image_data)
                      and not product.image_hidden else None),
        "buyer_name": buyer.name if buyer else None,
        "farmer_name": farmer.name if farmer else None,
        "transport_name": driver.name if driver else None,
        "transport_vehicle": (" · ".join(x for x in (driver.vehicle_type, driver.vehicle_reg) if x) or None) if driver else None,
        "payment_status": pay_status,
        # Live countdown for whatever the order is waiting on (see scheduler.countdown)
        "waiting_on": cd["waiting_on"],
        "action_deadline": _iso_z(cd["deadline"]),
        "seconds_left": cd["seconds_left"],
        "total_seconds": cd["total_seconds"],
        "eta_from": _iso_z(eta[0]) if eta else None,
        "eta_to": _iso_z(eta[1]) if eta else None,
    }


@router.post("", response_model=schemas.OrderOut)
def place_order(
    payload: schemas.OrderCreate,
    user: models.User = Depends(auth.require_role("buyer")),
    db: Session = Depends(get_db),
):
    if user.verified == "flagged":
        raise HTTPException(403, f"Your account has been flagged by an administrator, so you can't place orders: {user.verification_note or ''}".rstrip(": "))
    product = db.query(models.Product).filter(models.Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    if not product.active or not engine.zone_active(db, product.zone):
        raise HTTPException(400, "This listing is no longer available")
    qty = payload.quantity if payload.quantity and payload.quantity > 0 else 1.0

    # Don't let one buyer reserve unlimited stock without paying.
    pending = db.query(models.Order).filter(
        models.Order.buyer_id == user.id, models.Order.status == "pending").count()
    if pending >= MAX_PENDING_PER_BUYER:
        raise HTTPException(400, "You have too many orders still awaiting payment — "
                                 "pay for or cancel one before placing another")

    computed = engine.compute_product(db, product)
    urgency = 0.1 if not engine.is_perishable(product.category) else 1 - computed["freshness"]
    dropoff = user.zone or product.zone

    # Atomic, conditional stock decrement: the UPDATE only succeeds while there
    # is still enough stock, so two concurrent orders can't both "win" the same
    # units even on a real concurrent DB (the old read-then-write could).
    res = db.execute(
        update(models.Product)
        .where(models.Product.id == product.id,
               models.Product.active == True,            # noqa: E712
               models.Product.quantity >= qty)
        .values(quantity=models.Product.quantity - qty)
    )
    if res.rowcount != 1:
        db.rollback()
        fresh = db.query(models.Product).filter(models.Product.id == payload.product_id).first()
        left = fresh.quantity if fresh else 0
        raise HTTPException(400, f"Only {left:g} left in stock — reduce the quantity and try again")

    order = models.Order(
        product_id=product.id, buyer_id=user.id, farmer_id=product.farmer_id,
        price=computed["price"] * qty, quantity=qty, urgency_at_order=urgency, zone=product.zone,
        dropoff_zone=dropoff, delivery_address=user.address,
        distance_km=engine.delivery_distance_km(product.zone, dropoff),
    )
    db.add(order)
    # Unlist if that order took the last of the stock.
    db.execute(update(models.Product).where(models.Product.id == product.id, models.Product.quantity <= 0)
               .values(active=False, quantity=0))
    db.flush()
    # The farmer is only told about the order once it is paid (see payments_router.confirm_payment).
    notify(db, user.id, "order_update", "Order placed",
           f"{product.name} — complete your payment so the farmer can approve it.")
    db.commit()
    db.refresh(order)
    return _order_out(db, order)


@router.get("/mine", response_model=list[schemas.OrderOut])
def my_orders(user: models.User = Depends(auth.require_role("buyer")), db: Session = Depends(get_db)):
    orders = db.query(models.Order).filter(models.Order.buyer_id == user.id).order_by(models.Order.created_at.desc()).all()
    return [_order_out(db, o) for o in orders]


@router.get("/{order_id}/location")
def order_location(order_id: str, user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    """Live driver position for an order, for the buyer's tracking map. Only the
    order's buyer (or farmer/admin) may read it, and only while in transit."""
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if user.role != "admin" and user.id not in (order.buyer_id, order.farmer_id):
        raise HTTPException(403, "Not your order")
    eta = engine.live_eta(order)
    has_fix = order.status == "transit" and order.driver_lat is not None
    return {
        "status": order.status,
        "lat": order.driver_lat if has_fix else None,
        "lng": order.driver_lng if has_fix else None,
        "updated_at": _iso_z(order.driver_loc_at) if (has_fix and order.driver_loc_at) else None,
        "dropoff_zone": order.dropoff_zone or order.zone,
        "arrived_pickup": bool(order.arrived_pickup),
        "arrived_dropoff": bool(order.arrived_dropoff),
        "eta_from": _iso_z(eta[0]) if eta else None,
        "eta_to": _iso_z(eta[1]) if eta else None,
    }


@router.get("/farmer", response_model=list[schemas.OrderOut])
def farmer_orders(user: models.User = Depends(auth.require_role("farmer")), db: Session = Depends(get_db)):
    """Incoming orders for the current farmer's own products, newest first."""
    orders = db.query(models.Order).filter(models.Order.farmer_id == user.id).order_by(models.Order.created_at.desc()).all()
    paid = {r[0] for r in db.query(models.Payment.order_id).filter(models.Payment.status.in_(["paid", "refunded"]))}
    # an order the buyer hasn't paid for yet isn't the farmer's business
    return [_order_out(db, o) for o in orders if not (o.status == "pending" and o.id not in paid)]


def _own_order(db: Session, order_id: str, farmer: models.User) -> models.Order:
    order = db.query(models.Order).filter(models.Order.id == order_id, models.Order.farmer_id == farmer.id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/approve")
def approve_order(order_id: str, user: models.User = Depends(auth.require_role("farmer")),
                  db: Session = Depends(get_db)):
    """The farmer confirms they can fulfil a pending order. Only approved
    ('accepted') orders reach the drivers' delivery queue."""
    order = _own_order(db, order_id, user)
    if order.status != "pending":
        raise HTTPException(400, f"Only pending orders can be approved (this one is '{order.status}')")
    if _payment_status(db, order.id) != "paid":
        raise HTTPException(400, "The buyer hasn't completed payment for this order yet")
    deadline = scheduler.approve_deadline(db, order)
    if deadline and utcnow() >= deadline:
        # The sweep runs every ~20 s; don't let a late approval slip through the gap.
        cancel_and_refund(db, order, "farmer_timeout")
        db.commit()
        raise HTTPException(400, "Time ran out for this order - it was cancelled and the buyer refunded")
    order.status = "accepted"
    order.accepted_at = utcnow()           # starts the driver-claim clock
    if not order.handoff_code:
        import secrets as _secrets
        order.handoff_code = f"{_secrets.randbelow(10000):04d}"   # buyer reads this to the driver on delivery
    product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
    notify(db, order.buyer_id, "order_update", "Order approved",
           f"{user.name} approved your order for {product.name if product else 'your item'}. We're now finding a driver.")
    db.commit()
    return {"ok": True}


@router.post("/{order_id}/buyer-cancel")
def buyer_cancel_order(
    order_id: str,
    user: models.User = Depends(auth.require_role("buyer")),
    db: Session = Depends(get_db),
):
    """A buyer may cancel their own order while the farmer has not approved it.
    Paid orders are marked as refunded in sandbox mode and stock is restored.
    """
    order = db.query(models.Order).filter(
        models.Order.id == order_id, models.Order.buyer_id == user.id
    ).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status != "pending":
        raise HTTPException(400, "Only orders awaiting farmer approval can be cancelled")
    refunded = cancel_and_refund(db, order, "buyer_cancelled")
    db.commit()
    return {"ok": True, "refunded": refunded}


@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user: models.User = Depends(auth.require_role("farmer")),
    db: Session = Depends(get_db),
):
    """A farmer can decline/cancel one of their own incoming orders only until
    a driver has picked it up — i.e. while it is still 'pending' or
    'accepted'. Once it's 'transit' or 'delivered' a delivery is under way."""
    order = _own_order(db, order_id, user)
    if order.status not in ("pending", "accepted"):
        raise HTTPException(400, f"Can't cancel an order that is already '{order.status}'")
    refunded = cancel_and_refund(db, order, "farmer_declined")   # restores stock, refunds, tells the buyer
    db.commit()
    return {"ok": True, "refunded": refunded}


@router.post("/{order_id}/return")
def request_return(
    order_id: str,
    payload: schemas.ReturnRequest,
    user: models.User = Depends(auth.require_role("buyer")),
    db: Session = Depends(get_db),
):
    """A buyer asks to return a delivered order. Nothing is refunded yet: the
    request goes to an administrator, who approves (refund) or rejects it -
    see admin_router. Requests close RETURN_WINDOW_HOURS after delivery and an
    order can only be submitted for return once."""
    order = db.query(models.Order).filter(models.Order.id == order_id, models.Order.buyer_id == user.id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status == "return_requested":
        raise HTTPException(400, "A return for this order is already being reviewed")
    if order.status != "delivered":
        raise HTTPException(400, "Only delivered orders can be returned")
    if order.return_rejected:
        raise HTTPException(400, "A return for this order was already reviewed and declined")
    if order.delivered_at and utcnow() - order.delivered_at > timedelta(hours=RETURN_WINDOW_HOURS):
        raise HTTPException(400, f"Returns must be requested within {RETURN_WINDOW_HOURS} hours of delivery")
    order.status = "return_requested"
    order.return_reason = payload.reason
    order.return_requested_at = utcnow()
    product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
    pname = product.name if product else "an order"
    notify(db, order.buyer_id, "return", "Return request received",
           f"We've received your return request for {pname}. An AgriLink administrator will review it "
           f"and, if approved, refund R{order.price:.2f} to your original payment method.")
    notify(db, order.farmer_id, "order", "Return requested",
           f"{user.name} asked to return {pname}: \"{payload.reason}\". An administrator will review it.")
    for admin in db.query(models.User).filter(models.User.role == "admin").all():
        notify(db, admin.id, "order", "Return request to review",
               f"{user.name} asked to return {pname} (R{order.price:.2f}): \"{payload.reason}\"")
    db.commit()
    return {"ok": True, "status": "return_requested", "refunded": False}


@router.post("/rate")
def rate_order(
    payload: schemas.RatingCreate,
    user: models.User = Depends(auth.require_role("buyer")),
    db: Session = Depends(get_db),
):
    """After delivery: rate the product, the delivery (driver), the farmer and
    the AgriLink app experience. One rating per order."""
    order = db.query(models.Order).filter(models.Order.id == payload.order_id, models.Order.buyer_id == user.id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status not in ("delivered", "returned", "return_requested"):
        raise HTTPException(400, "Can only rate delivered orders")
    if order.rated:
        raise HTTPException(400, "Order already rated")
    product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
    comment = (payload.comment or "").strip() or None
    db.add(models.FreshnessRating(order_id=order.id, category=product.category, value=payload.freshness_value))
    db.add(models.ProductRating(product_id=order.product_id, order_id=order.id, buyer_id=user.id, value=payload.product_value))
    db.add(models.TrustRating(subject_id=order.farmer_id, order_id=order.id, value=payload.farmer_value, comment=comment))
    if payload.delivery_value and order.transport_id:
        db.add(models.TrustRating(subject_id=order.transport_id, order_id=order.id, value=payload.delivery_value))
        notify(db, order.transport_id, "rating", f"New {payload.delivery_value}★ delivery rating",
               f"{user.name} rated your delivery of {product.name}.")
    if payload.app_value:
        db.add(models.AppRating(user_id=user.id, order_id=order.id, value=payload.app_value,
                                comment=(payload.app_comment or "").strip() or None))
    order.rated = True
    notify(db, order.farmer_id, "rating", f"New {payload.farmer_value}★ rating",
           f"{user.name} rated {product.name}: product {payload.product_value}★, you {payload.farmer_value}★"
           + (f" - \"{comment}\"" if comment else "."))
    db.commit()
    return {"ok": True}
