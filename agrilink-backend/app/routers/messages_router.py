"""Order-scoped in-app messaging between the buyer, farmer and assigned driver.

(The SRS specified a Message entity that was never built; this implements it,
scoped to a single order so the three parties can coordinate a delivery.)
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas, auth, realtime
from ..notify import notify
from ..database import get_db

router = APIRouter(prefix="/messages", tags=["messages"])


def _participants(order: models.Order):
    return {x for x in (order.buyer_id, order.farmer_id, order.transport_id) if x}


def _require_participant(db: Session, order_id: str, user: models.User) -> models.Order:
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if user.role != "admin" and user.id not in _participants(order):
        raise HTTPException(403, "You are not part of this order")
    return order


def _name(db, uid):
    u = db.query(models.User.name).filter(models.User.id == uid).first()
    return u[0] if u else None


@router.get("/order/{order_id}")
def list_messages(order_id: str, user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    order = _require_participant(db, order_id, user)
    rows = db.query(models.Message).filter(models.Message.order_id == order_id) \
        .order_by(models.Message.created_at.asc()).all()
    # mark messages addressed to me as read
    db.query(models.Message).filter(models.Message.order_id == order_id,
                                    models.Message.sender_id != user.id,
                                    models.Message.read == False).update({"read": True})  # noqa: E712
    db.commit()
    return [{"id": m.id, "order_id": m.order_id, "sender_id": m.sender_id,
             "sender_name": _name(db, m.sender_id), "mine": m.sender_id == user.id,
             "body": m.body, "created_at": m.created_at.isoformat()} for m in rows]


@router.post("/order/{order_id}")
def send_message(order_id: str, payload: schemas.MessageCreate,
                 user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    order = _require_participant(db, order_id, user)
    body = payload.body.strip()
    if not body:
        raise HTTPException(400, "Message is empty")
    m = models.Message(order_id=order_id, sender_id=user.id, body=body)
    db.add(m)
    db.flush()
    # notify + live-push the other participants
    for uid in _participants(order) - {user.id}:
        notify(db, uid, "message", f"Message from {user.name}", body[:120])
        realtime.publish(uid, {"type": "message", "order_id": order_id,
                               "sender_name": user.name, "body": body})
    db.commit()
    return {"id": m.id, "order_id": order_id, "sender_id": user.id, "sender_name": user.name,
            "mine": True, "body": body, "created_at": m.created_at.isoformat()}


@router.get("/threads")
def my_threads(user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    """Orders this user has messages on, with the last message and unread count."""
    if user.role == "farmer":
        orders = db.query(models.Order).filter(models.Order.farmer_id == user.id)
    elif user.role == "transport":
        orders = db.query(models.Order).filter(models.Order.transport_id == user.id)
    else:
        orders = db.query(models.Order).filter(models.Order.buyer_id == user.id)
    out = []
    for o in orders.all():
        last = db.query(models.Message).filter(models.Message.order_id == o.id) \
            .order_by(models.Message.created_at.desc()).first()
        if not last:
            continue
        unread = db.query(func.count(models.Message.id)).filter(
            models.Message.order_id == o.id, models.Message.sender_id != user.id,
            models.Message.read == False).scalar()  # noqa: E712
        product = db.query(models.Product).filter(models.Product.id == o.product_id).first()
        out.append({"order_id": o.id, "product_name": product.name if product else None,
                    "last_body": last.body, "last_at": last.created_at.isoformat(), "unread": unread})
    out.sort(key=lambda x: x["last_at"], reverse=True)
    return out
