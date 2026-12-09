from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, update
from sqlalchemy.orm import Session

from .. import models, schemas, auth, engine, scheduler, realtime
from ..notify import notify
from ..database import get_db
from ..auth import utcnow

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


def _first_name(full):
    return (full or "").strip().split(" ")[0] if full else None


def _delivery(db: Session, o: models.Order, claimed_by=None) -> dict:
    """One delivery, in the shape the driver app needs.

    PRIVACY: the buyer's full name and street address are only disclosed to the
    driver who has actually CLAIMED the job (status transit/delivered and
    transport_id == this driver). In the open queue every driver would
    otherwise see every buyer's home address, which is a POPIA problem - so
    before claiming, a driver sees only a first name and the drop-off zone."""
    product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
    farmer = db.query(models.User).filter(models.User.id == o.farmer_id).first()
    buyer = db.query(models.User).filter(models.User.id == o.buyer_id).first()
    distance = o.distance_km if o.distance_km is not None else engine.delivery_distance_km(o.zone, o.dropoff_zone)
    assigned_to_me = claimed_by is not None and o.transport_id == claimed_by
    return {
        "id": o.id, "status": o.status,
        "zone": o.zone,                                   # pickup zone (kept for older clients)
        "pickup_zone": o.zone,
        "pickup_farm": farmer.name if farmer else None,
        "buyer_name": (buyer.name if buyer else None) if assigned_to_me else _first_name(buyer.name if buyer else None),
        "dropoff_zone": o.dropoff_zone or o.zone,
        "delivery_address": o.delivery_address if assigned_to_me else None,
        "distance_km": round(distance, 1),
        "urgency": o.urgency_at_order, "price": o.price, "quantity": o.quantity,
        "product_name": product.name if product else None,
        "category": product.category if product else None,
        "payout_estimate": engine.driver_payout(distance, o.urgency_at_order),
        "created_at": o.created_at.isoformat() if o.created_at else None,
        # an approved order nobody has claimed is auto-cancelled (and refunded) at this moment
        "claim_by": scheduler.claim_deadline(o).replace(microsecond=0).isoformat() + "Z" if o.status == "accepted" else None,
        "claim_seconds_left": max(0, int((scheduler.claim_deadline(o) - utcnow()).total_seconds())) if o.status == "accepted" else None,
        "claim_total_seconds": int(scheduler.limits()["cancel"].total_seconds()),
        "reminded": o.driver_reminded_at is not None,
        "reminders": o.driver_reminders or (1 if o.driver_reminded_at else 0),
        "picked_at": o.picked_at.isoformat() if o.picked_at else None,
        "delivered_at": o.delivered_at.isoformat() if o.delivered_at else None,
    }


def verified_driver(user: models.User = Depends(auth.require_role("transport"))) -> models.User:
    """Only drivers an admin has verified may see the open queue or claim jobs
    (claiming reveals the buyer's name and address)."""
    if user.verified == "flagged":
        raise HTTPException(403, f"Your account has been flagged by an administrator, so you can't see or accept deliveries: {user.verification_note or ''}".rstrip(": "))
    if user.verified != "verified":
        raise HTTPException(403, "Your driver account must be verified before you can see or accept deliveries")
    return user


def _start_of_today() -> datetime:
    now = utcnow()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


@router.get("/pending")
def pending_orders(zone: str = None, db: Session = Depends(get_db), user: models.User = Depends(verified_driver)):
    """The delivery queue: orders a farmer has approved that no driver has claimed yet."""
    q = db.query(models.Order).filter(models.Order.status == "accepted")
    if zone:
        q = q.filter(models.Order.zone == zone)
    # Soonest deadline first, so the job about to be cancelled is at the top.
    rows = sorted(q.all(), key=lambda o: scheduler.claim_deadline(o))
    return [_delivery(db, o, claimed_by=user.id) for o in rows]


@router.get("/mine")
def my_active_deliveries(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    orders = db.query(models.Order).filter(models.Order.transport_id == user.id, models.Order.status == "transit").all()
    return [_delivery(db, o, claimed_by=user.id) for o in orders]


@router.get("/history")
def delivery_history(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    orders = db.query(models.Order).filter(models.Order.transport_id == user.id, models.Order.status.in_(["delivered", "returned"])) \
        .order_by(models.Order.delivered_at.desc()).all()
    return [_delivery(db, o, claimed_by=user.id) for o in orders]


@router.get("/route")
def route(db: Session = Depends(get_db), user: models.User = Depends(verified_driver)):
    orders = db.query(models.Order).filter(models.Order.status == "accepted").all()
    stops = []
    for o in orders:
        d = _delivery(db, o, claimed_by=user.id)
        stops.append(d)
    if len(stops) < 2:
        return {"route": stops, "naive_loss": 0, "urgency_loss": 0}
    naive = engine.naive_route(stops)
    urgency = engine.urgency_route(stops, 1.5)
    return {
        "route": urgency,
        "naive_loss": engine.estimate_spoilage(naive),
        "urgency_loss": engine.estimate_spoilage(urgency),
    }


@router.post("/{order_id}/accept")
def accept(order_id: str, db: Session = Depends(get_db), user: models.User = Depends(verified_driver)):
    pending = db.query(models.Order).filter(models.Order.id == order_id, models.Order.status == "accepted",
                                            models.Order.transport_id == None).first()  # noqa: E711
    if pending and utcnow() >= scheduler.claim_deadline(pending):
        from ..lifecycle import cancel_order
        cancel_order(db, pending, "no_driver")
        db.commit()
        raise HTTPException(400, "Too late - the claim window closed, so this order was cancelled and refunded")
    # Conditional UPDATE so two drivers can't both claim the same job.
    res = db.execute(update(models.Order)
                     .where(models.Order.id == order_id, models.Order.status == "accepted",
                            models.Order.transport_id == None)  # noqa: E711
                     .values(status="transit", transport_id=user.id, picked_at=utcnow()))
    if res.rowcount != 1:
        db.rollback()
        raise HTTPException(400, "Order not available - it must be approved by the farmer and not already taken")
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
    notify(db, order.buyer_id, "delivery", "Your order is on the way",
           f"{user.name} has picked up {product.name if product else 'your order'} and is heading your way.")
    db.commit()
    return {"ok": True}


@router.post("/{order_id}/location")
def update_location(order_id: str, payload: schemas.LocationIn,
                    db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    """Driver streams their GPS position for an in-transit order they own. We
    store the last fix, geofence-check arrival at pickup/drop-off, and push the
    position live to the buyer's tracking map."""
    order = db.query(models.Order).filter(models.Order.id == order_id, models.Order.transport_id == user.id).first()
    if not order or order.status != "transit":
        raise HTTPException(400, "No in-transit order of yours with that id")
    order.driver_lat, order.driver_lng, order.driver_loc_at = payload.lat, payload.lng, utcnow()
    d_pick = engine.zone_distance_from(payload.lat, payload.lng, order.zone)
    d_drop = engine.zone_distance_from(payload.lat, payload.lng, order.dropoff_zone or order.zone)
    if d_pick is not None and d_pick <= engine.GEOFENCE_KM:
        order.arrived_pickup = True
    if d_drop is not None and d_drop <= engine.GEOFENCE_KM and not order.arrived_dropoff:
        order.arrived_dropoff = True
        notify(db, order.buyer_id, "delivery", "Your driver is arriving",
               "Your order is at your drop-off point.")
    eta = engine.live_eta(order)
    realtime.publish(order.buyer_id, {"type": "location", "order_id": order.id,
                                      "lat": payload.lat, "lng": payload.lng,
                                      "arrived_dropoff": bool(order.arrived_dropoff),
                                      "eta_from": eta[0].replace(microsecond=0).isoformat() + "Z" if eta else None})
    db.commit()
    return {"ok": True, "arrived_pickup": bool(order.arrived_pickup), "arrived_dropoff": bool(order.arrived_dropoff)}


@router.post("/{order_id}/deliver")
def deliver(order_id: str, payload: schemas.HandoffIn = None,
            db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    order = db.query(models.Order).filter(models.Order.id == order_id, models.Order.transport_id == user.id).first()
    if not order or order.status != "transit":
        raise HTTPException(400, "Order not in transit for you")
    # Hand-off verification: the buyer reads a 4-digit code to the driver, who
    # must enter it here. Confirms the goods reached the right person.
    if order.handoff_code:
        if not payload or payload.code.strip() != order.handoff_code:
            raise HTTPException(400, "Incorrect hand-off code — ask the buyer to read it again")
    order.status = "delivered"
    order.delivered_at = utcnow()
    distance = order.distance_km if order.distance_km is not None else engine.delivery_distance_km(order.zone, order.dropoff_zone)
    amount = engine.driver_payout(distance, order.urgency_at_order)
    db.add(models.Earning(transport_id=user.id, order_id=order.id, amount=amount))
    product = db.query(models.Product).filter(models.Product.id == order.product_id).first()
    pname = product.name if product else "your order"
    notify(db, order.buyer_id, "delivery", "Order delivered", f"{pname} has arrived. Tell us how it looked — rate it in My orders.")
    notify(db, order.farmer_id, "delivered_order", "Order delivered", f"{pname} reached the buyer. R{order.price:.2f} sale complete.")
    db.commit()
    return {"ok": True, "amount": amount}


@router.get("/earnings")
def earnings(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    rows = db.query(models.Earning).filter(models.Earning.transport_id == user.id).order_by(models.Earning.created_at.desc()).all()
    total = sum(r.amount for r in rows)
    week_start = utcnow() - timedelta(days=7)
    week_rows = [r for r in rows if r.created_at and r.created_at >= week_start]
    entries = []
    for r in rows:
        order = db.query(models.Order).filter(models.Order.id == r.order_id).first()
        product = db.query(models.Product).filter(models.Product.id == order.product_id).first() if order else None
        entries.append({
            "amount": r.amount, "order_id": r.order_id,
            "product_name": product.name if product else None,
            "zone": order.zone if order else None,
            "pickup_zone": order.zone if order else None,
            "dropoff_zone": (order.dropoff_zone or order.zone) if order else None,
            "created_at": r.created_at.isoformat(),
        })
    return {
        "total": round(total, 2),
        "week_total": round(sum(r.amount for r in week_rows), 2),
        "week_count": len(week_rows),
        "entries": entries,
    }


@router.get("/summary")
def summary(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    """Numbers for the driver dashboard."""
    today = _start_of_today()
    mine = db.query(models.Order).filter(models.Order.transport_id == user.id)
    delivered_today = mine.filter(models.Order.status == "delivered", models.Order.delivered_at >= today).count()
    total_trips = mine.filter(models.Order.status == "delivered").count()
    pending_pickups = mine.filter(models.Order.status == "transit").count()
    earnings_today = db.query(func.sum(models.Earning.amount)).filter(
        models.Earning.transport_id == user.id, models.Earning.created_at >= today).scalar() or 0
    queue_count = db.query(models.Order).filter(models.Order.status == "accepted").count()
    by_zone = {z: 0 for z in engine.ZONE_TEMP}
    for (zone,) in db.query(models.Order.zone).filter(models.Order.status.in_(["accepted", "transit", "delivered"])).all():
        if zone in by_zone:
            by_zone[zone] += 1
    return {
        "today_deliveries": delivered_today, "earnings_today": round(earnings_today, 2),
        "total_trips": total_trips, "pending_pickups": pending_pickups, "queue_count": queue_count,
        "by_zone": [{"zone": z, "count": c} for z, c in sorted(by_zone.items(), key=lambda kv: -kv[1])],
    }


@router.get("/profile")
def driver_profile(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("transport"))):
    total = db.query(models.Order).filter(models.Order.transport_id == user.id, models.Order.status == "delivered").count()
    avg = db.query(func.avg(models.TrustRating.value), func.count(models.TrustRating.id)) \
        .filter(models.TrustRating.subject_id == user.id).first()
    years = max(0.1, (utcnow() - (user.created_at or utcnow())).days / 365)
    return {
        "name": user.name, "provider_type": "Transport Provider",
        "vehicle_type": user.vehicle_type, "vehicle_reg": user.vehicle_reg, "zone": user.zone,
        "total_deliveries": total,
        "rating": round(avg[0], 1) if avg and avg[0] is not None else None,
        "rating_count": avg[1] if avg else 0,
        "years_active": round(years, 1),
    }
