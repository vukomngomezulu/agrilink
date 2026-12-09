from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas, auth, engine, audit, validators, notify, image_reports
from ..lifecycle import refund_payment
from ..database import get_db
from ..auth import utcnow

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/audit-log")
def audit_log(limit: int = 100, db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    """The administrator action trail (SRS 3.3.2), newest first."""
    rows = db.query(models.AuditLog).order_by(models.AuditLog.created_at.desc()).limit(min(limit, 500)).all()
    actors = {u.id: u.name for u in db.query(models.User.id, models.User.name)}
    return [{"id": r.id, "actor": actors.get(r.actor_id, r.actor_id), "action": r.action,
             "target": r.target, "detail": r.detail,
             "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]


@router.get("/stats")
def stats(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    products = db.query(models.Product).filter(models.Product.active == True).all()  # noqa: E712
    orders = db.query(models.Order).all()
    computed = [engine.compute_product(db, p) for p in products]
    avg_fresh = round(sum(c["freshness"] for c in computed) / len(computed) * 100, 1) if computed else 0
    at_risk = len([c for c in computed if c["freshness"] < 0.3])
    delivered = len([o for o in orders if o.status == "delivered"])
    transport_providers = db.query(models.User).filter(models.User.role == "transport").count()
    total_payouts = db.query(func.sum(models.Earning.amount)).scalar() or 0
    live_orders = [o for o in orders if o.status != "cancelled"]
    marketplace_value = sum(o.price for o in live_orders)
    fulfilment = round(delivered / len(live_orders) * 100, 1) if live_orders else 0
    return {
        "marketplace_value": round(marketplace_value, 2),
        "total_farmers": db.query(models.User).filter(models.User.role == "farmer").count(),
        "total_buyers": db.query(models.User).filter(models.User.role == "buyer").count(),
        "pending_verification": db.query(models.User).filter(models.User.role.in_(["farmer", "transport"]),
                                                             models.User.verified.in_(["pending", "unverified"])).count(),
        "flagged_users": db.query(models.User).filter(models.User.verified == "flagged").count(),
        "returns_to_review": sum(1 for o in orders if o.status == "return_requested"),
        "photo_reports_to_review": db.query(models.ImageReport.product_id).filter(
            models.ImageReport.status == "open").distinct().count(),
        "app_rating_avg": (lambda r: round(r[0], 1) if r[0] is not None else None)(db.query(func.avg(models.AppRating.value)).first()),
        "app_rating_count": db.query(models.AppRating).count(),
        "fulfilment_rate_pct": fulfilment,
        "total_listings": len(products),
        "total_orders": len(orders),
        "avg_freshness_pct": avg_fresh,
        "at_risk_listings": at_risk,
        "delivered_orders": delivered,
        "transport_providers": transport_providers,
        "total_delivery_payouts": round(total_payouts, 2),
    }


def _review_row(db, u: models.User) -> dict:
    age = validators.age_on(u.date_of_birth) if u.date_of_birth else None
    listings = db.query(models.Product).filter(models.Product.farmer_id == u.id).count() if u.role == "farmer" else None
    col = {"farmer": models.Order.farmer_id, "transport": models.Order.transport_id}.get(u.role, models.Order.buyer_id)
    orders = db.query(models.Order).filter(col == u.id).count()
    avg = db.query(func.avg(models.TrustRating.value), func.count(models.TrustRating.id)) \
        .filter(models.TrustRating.subject_id == u.id).first()
    return {"id": u.id, "role": u.role, "name": u.name, "first_name": u.first_name, "last_name": u.last_name,
            "gender": u.gender, "date_of_birth": u.date_of_birth.isoformat() if u.date_of_birth else None, "age": age,
            "email": u.email, "email_verified": u.email_verified is not False,
            "email_verified_at": u.email_verified_at.isoformat() if u.email_verified_at else None,
            "phone": u.phone, "address": u.address, "zone": u.zone,
            "vehicle_type": u.vehicle_type, "vehicle_reg": u.vehicle_reg,
            "status": u.verified, "flag_reason": u.verification_note,
            "flagged_at": u.flagged_at.isoformat() if u.flagged_at else None,
            "registered": u.created_at.isoformat() if u.created_at else None,
            "listings": listings, "orders": orders,
            "rating_avg": round(avg[0], 1) if avg and avg[0] is not None else None, "rating_count": avg[1] if avg else 0}


@router.get("/verification-queue")
def verification_queue(role: Optional[str] = None, db: Session = Depends(get_db),
                       user: models.User = Depends(auth.require_role("admin"))):
    """Farmers and drivers (or ?role=buyer) for review. Accounts verify
    themselves by email at registration; the admin reviews them and flags any
    they're not happy with. Flagged first, then newest."""
    roles = [role] if role in ("farmer", "transport", "buyer") else ["farmer", "transport"]
    people = db.query(models.User).filter(models.User.role.in_(roles)).order_by(models.User.created_at.desc()).all()
    rank = {"flagged": 0, "pending": 1, "rejected": 1, "verified": 2, "unverified": 3}
    rows = [_review_row(db, u) for u in people]
    rows.sort(key=lambda r: rank.get(r["status"], 4))
    return rows


def _reviewable(db, user_id) -> models.User:
    u = db.query(models.User).filter(models.User.id == user_id, models.User.role.in_(["farmer", "transport", "buyer"])).first()
    if not u:
        raise HTTPException(404, "User not found")
    return u


@router.post("/flag/{user_id}")
def flag_user(user_id: str, payload: schemas.ReasonIn, db: Session = Depends(get_db),
              user: models.User = Depends(auth.require_role("admin"))):
    """Flag an account the admin isn't happy with. The reason is emailed. While
    flagged: a farmer's listings are hidden and they can't list; a driver can't
    see or accept deliveries; a buyer can't place orders."""
    u = _reviewable(db, user_id)
    u.verified = "flagged"
    u.verification_note = payload.reason
    u.flagged_at = utcnow()
    audit.record(db, user.id, "flag_user", target=u.id, detail=payload.reason)
    effect = {"farmer": "your listings are hidden from buyers and you can't add new ones",
              "transport": "you can't see or accept deliveries",
              "buyer": "you can't place new orders"}[u.role]
    notify.notify(db, u.id, "moderation", "Your AgriLink account has been flagged",
                  f"An AgriLink administrator has flagged your account.\n\nReason: {payload.reason}\n\n"
                  f"Until this is resolved, {effect}. If you think this is a mistake, or once you've fixed the "
                  "problem, contact us through the Contact page.")
    db.commit()
    return {"ok": True, "status": "flagged"}


@router.post("/unflag/{user_id}")
def unflag_user(user_id: str, db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    """Clear a flag (or approve an older v0.8 'pending'/'rejected' account)."""
    u = _reviewable(db, user_id)
    if u.email_verified is False:
        raise HTTPException(400, "This person hasn't confirmed their email yet")
    was = u.verified
    u.verified = "verified"
    u.verification_note = None
    u.flagged_at = None
    u.verified_at = u.verified_at or utcnow()
    audit.record(db, user.id, "unflag_user", target=u.id, detail=f"was {was}")
    notify.notify(db, u.id, "moderation", "Your AgriLink account is active again",
                  "An AgriLink administrator has reviewed your account and removed the flag. Everything is back to normal.")
    db.commit()
    return {"ok": True, "status": "verified"}


# Older clients / bookmarks: /admin/verify/{id} = unflag.
router.add_api_route("/verify/{user_id}", unflag_user, methods=["POST"])


@router.get("/buyers")
def list_buyers(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    buyers = db.query(models.User).filter(models.User.role == "buyer").order_by(models.User.created_at.desc()).all()
    out = []
    for b in buyers:
        order_count = db.query(models.Order).filter(models.Order.buyer_id == b.id).count()
        out.append({"id": b.id, "name": b.name, "email": b.email, "phone": b.phone, "zone": b.zone, "order_count": order_count,
                    "status": b.verified, "flag_reason": b.verification_note,
                    "joined": b.created_at.isoformat() if b.created_at else None})
    return out


@router.get("/products")
def list_all_products(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    """All listings including unlisted ones, for admin moderation — unlike
    GET /products (buyer-facing), which only ever shows active listings."""
    products = db.query(models.Product).order_by(models.Product.harvest_ts.desc()).all()
    out = []
    for p in products:
        farmer = db.query(models.User).filter(models.User.id == p.farmer_id).first()
        out.append({
            "id": p.id, "name": p.name, "category": p.category, "base_price": p.base_price,
            "top_category": engine.top_category(p.category),
            "price": engine.compute_product(db, p)["price"],
            "zone": p.zone, "active": p.active, "quantity": p.quantity, "farmer_name": farmer.name if farmer else None,
            "image_check": p.image_check, "admin_removed": bool(p.admin_removed), "removal_reason": p.removal_reason,
            "image_hidden": bool(p.image_hidden), "open_image_reports": len(image_reports.open_reports(db, p.id)),
            "image_url": f"/products/{p.id}/image" if (p.image_path or p.image_data) else None,
        })
    return out


@router.post("/products/{product_id}/remove")
def admin_remove_product(product_id: str, payload: schemas.ReasonIn, db: Session = Depends(get_db),
                         user: models.User = Depends(auth.require_role("admin"))):
    """Moderation: unlist any product, with a reason that is emailed to the
    farmer. Soft delete (order history keeps its link); the farmer can't relist it."""
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    product.active = False
    product.admin_removed = True
    product.removal_reason = payload.reason
    audit.record(db, user.id, "remove_listing", target=product_id, detail=f"{product.name}: {payload.reason}")
    notify.notify(db, product.farmer_id, "moderation", f"Your listing \"{product.name}\" was removed",
                  f"An AgriLink administrator removed your listing \"{product.name}\" from the marketplace.\n\n"
                  f"Reason: {payload.reason}\n\nIf you think this was a mistake, reply via the Contact page.")
    db.commit()
    return {"ok": True}


@router.get("/orders")
def list_all_orders(status: Optional[str] = None, zone: Optional[str] = None,
                    date_from: Optional[str] = None, date_to: Optional[str] = None,
                    db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    q = db.query(models.Order)
    if status:
        q = q.filter(models.Order.status == status)
    if zone:
        q = q.filter(models.Order.zone == zone)
    try:
        if date_from:
            q = q.filter(models.Order.created_at >= datetime.fromisoformat(date_from))
        if date_to:
            q = q.filter(models.Order.created_at < datetime.fromisoformat(date_to) + timedelta(days=1))
    except ValueError:
        raise HTTPException(400, "Dates must look like 2026-09-24")
    orders = q.order_by(models.Order.created_at.desc()).all()
    out = []
    for o in orders:
        product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
        buyer = db.query(models.User).filter(models.User.id == o.buyer_id).first()
        farmer = db.query(models.User).filter(models.User.id == o.farmer_id).first()
        driver = db.query(models.User).filter(models.User.id == o.transport_id).first() if o.transport_id else None
        out.append({
            "id": o.id, "product_name": product.name if product else None,
            "buyer_name": buyer.name if buyer else None, "farmer_name": farmer.name if farmer else None,
            "transport_name": driver.name if driver else None,
            "price": o.price, "zone": o.zone, "status": o.status,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        })
    return out


@router.get("/orders/summary")
def orders_summary(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    now = utcnow()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week = now - timedelta(days=7)
    orders = db.query(models.Order).all()
    done = [o for o in orders if o.status == "delivered" and o.delivered_at and o.created_at]
    avg_hours = round(sum((o.delivered_at - o.created_at).total_seconds() for o in done) / len(done) / 3600, 1) if done else None
    return {
        "orders_today": len([o for o in orders if o.created_at and o.created_at >= today]),
        "delivered_this_week": len([o for o in orders if o.status == "delivered" and o.delivered_at and o.delivered_at >= week]),
        "cancelled_this_week": len([o for o in orders if o.status == "cancelled" and o.created_at and o.created_at >= week]),
        "avg_fulfilment_hours": avg_hours,
    }


@router.get("/zone-breakdown")
def zone_breakdown(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    """Listings and order demand per KZN zone, for the admin demand overview chart."""
    zones = list(engine.ZONE_TEMP.keys())
    out = []
    for z in zones:
        listing_count = db.query(models.Product).filter(models.Product.zone == z, models.Product.active == True).count()  # noqa: E712
        order_count = db.query(models.Order).filter(models.Order.zone == z).count()
        out.append({"zone": z, "listings": listing_count, "orders": order_count})
    return out


@router.get("/demand-trend")
def demand_trend(zone: Optional[str] = None, days: int = 30, db: Session = Depends(get_db),
                 user: models.User = Depends(auth.require_role("admin"))):
    """Orders placed per day over the last `days` days (optionally one zone)."""
    days = max(7, min(days, 90))
    start = (utcnow() - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    q = db.query(models.Order).filter(models.Order.created_at >= start)
    if zone:
        q = q.filter(models.Order.zone == zone)
    buckets = {}
    for o in q.all():
        key = o.created_at.date().isoformat()
        buckets[key] = buckets.get(key, 0) + 1
    out = []
    for i in range(days):
        d = (start + timedelta(days=i)).date().isoformat()
        out.append({"date": d, "orders": buckets.get(d, 0)})
    return out


class ZoneToggle(BaseModel):
    active: bool


@router.get("/zones")
def list_zones(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    return [{"zone": z, "active": engine.zone_active(db, z)} for z in engine.ZONE_TEMP]


@router.put("/zones/{zone}")
def set_zone(zone: str, payload: ZoneToggle, db: Session = Depends(get_db),
             user: models.User = Depends(auth.require_role("admin"))):
    """Switch a pilot zone on/off in the marketplace. Listings in an inactive
    zone are hidden from buyers and can't be ordered; nothing is deleted."""
    if zone not in engine.ZONE_TEMP:
        raise HTTPException(404, "Unknown zone")
    row = db.query(models.ZoneSetting).filter(models.ZoneSetting.zone == zone).first()
    if not row:
        row = models.ZoneSetting(zone=zone, active=payload.active)
        db.add(row)
    else:
        row.active = payload.active
    audit.record(db, user.id, "set_zone", target=zone, detail=f"active={payload.active}")
    db.commit()
    return {"zone": zone, "active": row.active}


# ------------------------------------------------------------- return reviews
@router.get("/returns")
def list_returns(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    """Return requests: those waiting for review first, then recently reviewed."""
    rows = db.query(models.Order).filter(
        (models.Order.status == "return_requested") | (models.Order.return_reviewed_at != None)  # noqa: E711
    ).order_by(models.Order.return_requested_at.desc()).limit(200).all()
    names = {u.id: u.name for u in db.query(models.User.id, models.User.name)}
    out = []
    for o in rows:
        product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
        pay = db.query(models.Payment).filter(models.Payment.order_id == o.id).order_by(models.Payment.created_at.desc()).first()
        out.append({
            "id": o.id, "status": o.status, "product_name": product.name if product else None,
            "buyer_name": names.get(o.buyer_id), "farmer_name": names.get(o.farmer_id),
            "transport_name": names.get(o.transport_id), "price": o.price, "quantity": o.quantity, "zone": o.zone,
            "reason": o.return_reason, "payment_status": pay.status if pay else "unpaid",
            "delivered_at": o.delivered_at.isoformat() if o.delivered_at else None,
            "requested_at": o.return_requested_at.isoformat() if o.return_requested_at else None,
            "reviewed_at": o.return_reviewed_at.isoformat() if o.return_reviewed_at else None,
            "review_note": o.return_review_note, "reviewed_by": names.get(o.return_reviewed_by),
            "outcome": "approved" if o.status == "returned" else ("rejected" if o.return_rejected else None),
        })
    out.sort(key=lambda r: 0 if r["status"] == "return_requested" else 1)
    return out


def _pending_return(db, order_id) -> models.Order:
    o = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not o:
        raise HTTPException(404, "Order not found")
    if o.status != "return_requested":
        raise HTTPException(400, f"This order has no return waiting for review (it is '{o.status}')")
    return o


@router.post("/returns/{order_id}/approve")
def approve_return(order_id: str, payload: schemas.ReviewNoteIn, db: Session = Depends(get_db),
                   user: models.User = Depends(auth.require_role("admin"))):
    """Approve a return: the order becomes 'returned' and ONLY NOW is the
    payment refunded (sandbox). Buyer and farmer are told."""
    o = _pending_return(db, order_id)
    o.status = "returned"
    o.return_reviewed_at = utcnow()
    o.return_reviewed_by = user.id
    o.return_review_note = (payload.note or "").strip() or None
    refunded = refund_payment(db, o) is not None
    product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
    pname = product.name if product else "your order"
    note = f"Your return of {pname} was approved."
    if refunded:
        note += f" R{o.price:.2f} has been refunded to your original payment method (sandbox - no real money moves)."
    if o.return_review_note:
        note += f"\n\nNote from the reviewer: {o.return_review_note}"
    notify.notify(db, o.buyer_id, "return", "Return approved", note)
    notify.notify(db, o.farmer_id, "order", "Return approved",
                  f"The return of {pname} was approved by an administrator and the buyer was refunded.")
    audit.record(db, user.id, "approve_return", target=o.id, detail=o.return_review_note)
    db.commit()
    return {"ok": True, "status": "returned", "refunded": refunded}


@router.post("/returns/{order_id}/reject")
def reject_return(order_id: str, payload: schemas.ReasonIn, db: Session = Depends(get_db),
                  user: models.User = Depends(auth.require_role("admin"))):
    """Decline a return: the order goes back to 'delivered', nothing is
    refunded, and the buyer is told why. It can't be re-submitted."""
    o = _pending_return(db, order_id)
    o.status = "delivered"
    o.return_rejected = True
    o.return_reviewed_at = utcnow()
    o.return_reviewed_by = user.id
    o.return_review_note = payload.reason
    product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
    pname = product.name if product else "your order"
    notify.notify(db, o.buyer_id, "return", "Return not approved",
                  f"Your return request for {pname} was reviewed and not approved, so no refund was made.\n\n"
                  f"Reason: {payload.reason}")
    notify.notify(db, o.farmer_id, "order", "Return declined",
                  f"The return request for {pname} was declined by an administrator. The sale stands.")
    audit.record(db, user.id, "reject_return", target=o.id, detail=payload.reason)
    db.commit()
    return {"ok": True, "status": "delivered", "refunded": False}


# ------------------------------------------------------------------ feedback
@router.get("/feedback")
def feedback(db: Session = Depends(get_db), user: models.User = Depends(auth.require_role("admin"))):
    """Buyer ratings after delivery: averages for the app, products, deliveries
    and farmers, the latest app-experience comments, and per-product averages."""
    def agg(q):
        avg, n = q.first()
        return {"avg": round(avg, 2) if avg is not None else None, "count": n or 0}
    drivers = [u.id for u in db.query(models.User.id).filter(models.User.role == "transport")]
    farmers = [u.id for u in db.query(models.User.id).filter(models.User.role == "farmer")]
    summary = {
        "app": agg(db.query(func.avg(models.AppRating.value), func.count(models.AppRating.id))),
        "product": agg(db.query(func.avg(models.ProductRating.value), func.count(models.ProductRating.id))),
        "delivery": agg(db.query(func.avg(models.TrustRating.value), func.count(models.TrustRating.id))
                        .filter(models.TrustRating.subject_id.in_(drivers or [""]))),
        "farmer": agg(db.query(func.avg(models.TrustRating.value), func.count(models.TrustRating.id))
                      .filter(models.TrustRating.subject_id.in_(farmers or [""]))),
    }
    dist = {i: 0 for i in range(1, 6)}
    for (v,) in db.query(models.AppRating.value):
        dist[v] = dist.get(v, 0) + 1
    names = {u.id: u.name for u in db.query(models.User.id, models.User.name)}
    recent = [{"value": r.value, "comment": r.comment, "buyer": names.get(r.user_id), "order_id": r.order_id,
               "created_at": r.created_at.isoformat() if r.created_at else None}
              for r in db.query(models.AppRating).order_by(models.AppRating.created_at.desc()).limit(100)]
    per_product = []
    for pid, avg, n in db.query(models.ProductRating.product_id, func.avg(models.ProductRating.value),
                                func.count(models.ProductRating.id)).group_by(models.ProductRating.product_id):
        p = db.query(models.Product).filter(models.Product.id == pid).first()
        per_product.append({"product_id": pid, "name": p.name if p else "?", "farmer": names.get(p.farmer_id) if p else None,
                            "avg": round(avg, 2), "count": n})
    per_product.sort(key=lambda x: (x["avg"], -x["count"]))
    return {"summary": summary, "app_distribution": dist, "recent_app_feedback": recent, "products": per_product}


# ------------------------------------------------------------ photo reports (v0.9.3)
@router.get("/image-reports")
def list_image_reports(status: str = "open", db: Session = Depends(get_db),
                       user: models.User = Depends(auth.require_role("admin"))):
    """Listings whose photo buyers reported, most-reported first. status=open
    (default) or all."""
    q = db.query(models.ImageReport)
    if status == "open":
        q = q.filter(models.ImageReport.status == "open")
    rows = q.order_by(models.ImageReport.created_at.desc()).all()
    by_product: dict = {}
    for r in rows:
        by_product.setdefault(r.product_id, []).append(r)
    users = {u.id: u for u in db.query(models.User).filter(
        models.User.id.in_({r.reporter_id for r in rows} | {r.reviewed_by for r in rows if r.reviewed_by}))} if rows else {}
    out = []
    for pid, reps in by_product.items():
        p = db.query(models.Product).filter(models.Product.id == pid).first()
        if not p:
            continue
        farmer = db.query(models.User).filter(models.User.id == p.farmer_id).first()
        out.append({
            "product_id": p.id, "product_name": p.name, "category": p.category, "zone": p.zone,
            "farmer_name": farmer.name if farmer else None, "farmer_id": p.farmer_id,
            "active": p.active, "admin_removed": bool(p.admin_removed), "image_hidden": bool(p.image_hidden),
            "image_check": p.image_check,
            "image_url": f"/products/{p.id}/image" + (f"?v={int(p.image_updated_at.timestamp())}" if p.image_updated_at else "")
                         if (p.image_path or p.image_data) else None,
            "weight": image_reports.weight([r for r in reps if r.status == "open"]),
            "hide_at": image_reports.hide_weight(),
            "reports": [{"id": r.id, "reason": r.reason, "reason_label": image_reports.REASON_LABEL.get(r.reason, r.reason),
                         "note": r.note, "status": r.status, "verified_purchase": bool(r.verified_purchase),
                         "reporter": users[r.reporter_id].name if r.reporter_id in users else None,
                         "created_at": r.created_at.isoformat() if r.created_at else None} for r in reps],
        })
    out.sort(key=lambda x: (-x["weight"], x["product_name"]))
    return out


def _reported_product(db, product_id) -> models.Product:
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(404, "Product not found")
    return p


@router.post("/image-reports/{product_id}/dismiss")
def dismiss_image_reports(product_id: str, payload: schemas.AdminNoteIn = None, db: Session = Depends(get_db),
                          user: models.User = Depends(auth.require_role("admin"))):
    """The photo is fine: close the reports and show it again."""
    p = _reported_product(db, product_id)
    n = len(image_reports.open_reports(db, p.id))
    image_reports.close_reports(db, p, "dismissed", user)
    was_hidden = bool(p.image_hidden)
    p.image_hidden, p.image_hidden_at = False, None
    audit.record(db, user.id, "dismiss_photo_reports", target=p.id,
                 detail=f"{p.name}: {n} report(s) dismissed" + (f" - {payload.note}" if payload and payload.note else ""))
    if was_hidden:
        notify.notify(db, p.farmer_id, "moderation", f"Photo restored: \"{p.name}\"",
                      f"An AgriLink administrator reviewed the reports about your photo of \"{p.name}\" and restored it.")
    db.commit()
    return {"ok": True, "dismissed": n}


@router.post("/image-reports/{product_id}/uphold")
def uphold_image_reports(product_id: str, payload: schemas.ReasonIn, db: Session = Depends(get_db),
                         user: models.User = Depends(auth.require_role("admin"))):
    """The photo is wrong: keep it hidden until the farmer uploads a real one."""
    p = _reported_product(db, product_id)
    n = len(image_reports.open_reports(db, p.id))
    image_reports.close_reports(db, p, "upheld", user)
    p.image_hidden, p.image_hidden_at = True, utcnow()
    audit.record(db, user.id, "hide_photo", target=p.id, detail=f"{p.name}: {payload.reason}")
    notify.notify(db, p.farmer_id, "moderation", f"Photo removed: \"{p.name}\"",
                  f"An AgriLink administrator hid the photo of \"{p.name}\" from the marketplace.\n\nReason: {payload.reason}"
                  "\n\nYour listing is still on sale. Upload a real photo of the item under My listings → Change photo.")
    db.commit()
    return {"ok": True, "upheld": n}
