"""Things every signed-in user has: notifications, saved payment methods,
(for farmers and drivers) identity verification status, and POPIA export/erasure."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(tags=["account"])

# ------------------------------------------------------------- notifications
@router.get("/notifications")
def list_notifications(user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Notification).filter(models.Notification.user_id == user.id) \
        .order_by(models.Notification.created_at.desc()).limit(60).all()
    return [{"id": n.id, "kind": n.kind, "title": n.title, "body": n.body, "read": n.read,
             "created_at": n.created_at.isoformat()} for n in rows]


@router.post("/notifications/read-all")
def read_all(user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    db.query(models.Notification).filter(models.Notification.user_id == user.id, models.Notification.read == False) \
        .update({"read": True})  # noqa: E712
    db.commit()
    return {"ok": True}


@router.post("/notifications/{notification_id}/read")
def read_one(notification_id: str, user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    n = db.query(models.Notification).filter(models.Notification.id == notification_id, models.Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(404, "Notification not found")
    n.read = True
    db.commit()
    return {"ok": True}


# ----------------------------------------------------------- payment methods
def _pm(m: models.PaymentMethod) -> dict:
    return {"id": m.id, "kind": m.kind, "label": m.label, "last4": m.last4, "is_default": m.is_default}


@router.get("/me/payment-methods")
def list_payment_methods(user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    rows = db.query(models.PaymentMethod).filter(models.PaymentMethod.user_id == user.id) \
        .order_by(models.PaymentMethod.created_at.asc()).all()
    return [_pm(m) for m in rows]


@router.post("/me/payment-methods")
def add_payment_method(payload: schemas.PaymentMethodIn, user: models.User = Depends(auth.get_current_user),
                       db: Session = Depends(get_db)):
    if payload.kind not in ("card", "eft", "bank"):
        raise HTTPException(400, "kind must be card, eft or bank")
    last4 = (payload.last4 or "").strip()
    if last4 and not (last4.isdigit() and len(last4) == 4):
        raise HTTPException(400, "last4 must be exactly 4 digits")
    existing = db.query(models.PaymentMethod).filter(models.PaymentMethod.user_id == user.id).count()
    make_default = payload.is_default or existing == 0
    if make_default:
        db.query(models.PaymentMethod).filter(models.PaymentMethod.user_id == user.id).update({"is_default": False})
    m = models.PaymentMethod(user_id=user.id, kind=payload.kind, label=payload.label.strip(),
                             last4=last4 or None, is_default=make_default)
    db.add(m)
    db.commit()
    db.refresh(m)
    return _pm(m)


@router.delete("/me/payment-methods/{method_id}")
def delete_payment_method(method_id: str, user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    m = db.query(models.PaymentMethod).filter(models.PaymentMethod.id == method_id, models.PaymentMethod.user_id == user.id).first()
    if not m:
        raise HTTPException(404, "Payment method not found")
    was_default = m.is_default
    db.delete(m)
    db.flush()
    if was_default:
        nxt = db.query(models.PaymentMethod).filter(models.PaymentMethod.user_id == user.id).first()
        if nxt:
            nxt.is_default = True
    db.commit()
    return {"ok": True}


# ------------------------------------------------------- account status
@router.get("/me/verification")
def my_verification(user: models.User = Depends(auth.get_current_user)):
    """The signed-in person's account status: verified, or flagged by an admin
    (with the reason they were emailed)."""
    return {"status": user.verified, "note": user.verification_note,
            "email_verified": user.email_verified is not False,
            "flagged_at": user.flagged_at.isoformat() if user.flagged_at else None,
            "verified_at": user.verified_at.isoformat() if user.verified_at else None}


# ---------------------------------------------------- POPIA: export & erasure
@router.get("/me/export")
def export_my_data(user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    """Everything AgriLink holds about the signed-in user, as JSON (data-subject
    access / portability)."""
    def ser(obj, *fields):
        return {f: (getattr(obj, f).isoformat() if hasattr(getattr(obj, f), "isoformat") else getattr(obj, f))
                for f in fields}
    orders = db.query(models.Order).filter(
        (models.Order.buyer_id == user.id) | (models.Order.farmer_id == user.id) | (models.Order.transport_id == user.id)).all()
    payments = db.query(models.Payment).join(models.Order, models.Payment.order_id == models.Order.id) \
        .filter(models.Order.buyer_id == user.id).all()
    products = db.query(models.Product).filter(models.Product.farmer_id == user.id).all()
    messages = db.query(models.Message).filter(models.Message.sender_id == user.id).all()
    return {
        "profile": ser(user, "id", "name", "first_name", "last_name", "email", "username",
                       "phone", "address", "role", "zone", "gender", "date_of_birth", "verified", "created_at"),
        "orders": [ser(o, "id", "status", "price", "quantity", "zone", "created_at") for o in orders],
        "payments": [ser(p, "id", "amount", "method", "status", "card_last4", "created_at") for p in payments],
        "listings": [ser(p, "id", "name", "category", "base_price", "zone", "created_at") for p in products],
        "messages": [ser(m, "id", "order_id", "body", "created_at") for m in messages],
    }


@router.delete("/me")
def delete_my_account(payload: schemas.DeleteAccountRequest,
                      user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    """Right to erasure. Requires the password. Refused while the user has an
    order in flight. Personal data is removed and the account is anonymised;
    completed order rows are kept (anonymised) so the other party's history and
    the marketplace figures stay intact."""
    if not auth.verify_password(payload.password, user.hashed_password):
        raise HTTPException(400, "Password is incorrect")
    inflight = db.query(models.Order).filter(
        ((models.Order.buyer_id == user.id) | (models.Order.farmer_id == user.id) | (models.Order.transport_id == user.id)),
        models.Order.status.in_(["pending", "accepted", "transit", "return_requested"])).count()
    if inflight:
        raise HTTPException(400, "You have orders in progress — finish or cancel them before deleting your account")

    # remove directly personal/contactable data
    from .. import images
    for p in db.query(models.Product).filter(models.Product.farmer_id == user.id).all():
        images.delete(p.image_path, p.thumb_path)
        p.active = False
        p.image_path = p.thumb_path = p.image_data = None
    db.query(models.Document).filter(models.Document.user_id == user.id).delete()
    db.query(models.PaymentMethod).filter(models.PaymentMethod.user_id == user.id).delete()
    db.query(models.Notification).filter(models.Notification.user_id == user.id).delete()

    # anonymise the account (keeps FK integrity for historical orders)
    user.name = "Deleted user"
    user.first_name = user.last_name = user.phone = user.address = None
    user.email = f"deleted+{user.id}@removed.local"
    user.username = None
    import secrets as _secrets
    user.hashed_password = auth.hash_password(_secrets.token_urlsafe(24))
    user.email_2fa_enabled = False
    user.code_hash = user.code_purpose = user.code_expires = None
    user.gender = None
    user.date_of_birth = None
    user.verified = "pending"
    user.session_version = (user.session_version or 0) + 1   # kill all sessions
    db.commit()
    return {"ok": True}
