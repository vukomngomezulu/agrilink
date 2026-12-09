"""Permanently remove a user and everything that only exists because of them.

Used to take the old demo farmer "Nomsa Mthembu" (farmer@example.com, created
by seed.py up to v0.9.2) out of existing databases. It is also exposed as a
command-line tool for removing any other test account:

    docker compose exec api python remove_user.py --email someone@example.com

What is deleted for a FARMER:
  * the user row, their saved payment methods, verification documents and
    notifications
  * every listing they own (and the photo files on disk)
  * every order on those listings, with its payments, chat messages, ratings,
    driver earnings and photo reports
  * notifications sent to OTHER users that name this person (e.g. "Nomsa
    Mthembu approved your order ...")

This is a hard delete, unlike DELETE /me (which anonymises a real account so
order history stays intact). Use it only for demo / test accounts.
"""
import os

from sqlalchemy import or_
from sqlalchemy.orm import Session

from . import images, models

# The seeded demo farmer. Matched on BOTH the demo email and the demo name or
# username, so a real farmer who happens to be called Nomsa is never touched.
DEMO_FARMER_EMAIL = "farmer@example.com"
DEMO_FARMER_NAMES = ("nomsa mthembu",)
DEMO_FARMER_USERNAMES = ("nomsa",)


def _orders_for(db: Session, user: models.User):
    q = db.query(models.Order).filter(or_(models.Order.farmer_id == user.id, models.Order.buyer_id == user.id))
    product_ids = [p.id for p in db.query(models.Product.id).filter(models.Product.farmer_id == user.id)]
    if product_ids:
        q = db.query(models.Order).filter(or_(models.Order.farmer_id == user.id, models.Order.buyer_id == user.id,
                                              models.Order.product_id.in_(product_ids)))
    return q.all(), product_ids


def purge_user(db: Session, user: models.User) -> dict:
    """Hard-delete `user` and all rows that depend on them. The caller commits."""
    counts = {"orders": 0, "products": 0, "notifications": 0}
    orders, product_ids = _orders_for(db, user)
    order_ids = [o.id for o in orders]

    if order_ids:
        for model in (models.Payment, models.Message, models.FreshnessRating, models.Earning,
                      models.ProductRating, models.AppRating):
            db.query(model).filter(model.order_id.in_(order_ids)).delete(synchronize_session=False)
        db.query(models.TrustRating).filter(models.TrustRating.order_id.in_(order_ids)).delete(synchronize_session=False)
        db.query(models.Order).filter(models.Order.id.in_(order_ids)).delete(synchronize_session=False)
        counts["orders"] = len(order_ids)

    if product_ids:
        if hasattr(models, "ImageReport"):
            db.query(models.ImageReport).filter(models.ImageReport.product_id.in_(product_ids)).delete(synchronize_session=False)
        db.query(models.ProductRating).filter(models.ProductRating.product_id.in_(product_ids)).delete(synchronize_session=False)
        for p in db.query(models.Product).filter(models.Product.id.in_(product_ids)).all():
            images.delete(p.image_path, p.thumb_path)
        db.query(models.Product).filter(models.Product.id.in_(product_ids)).delete(synchronize_session=False)
        counts["products"] = len(product_ids)

    # Ratings ABOUT this person, reports they filed, their own data.
    db.query(models.TrustRating).filter(models.TrustRating.subject_id == user.id).delete(synchronize_session=False)
    if hasattr(models, "ImageReport"):
        db.query(models.ImageReport).filter(models.ImageReport.reporter_id == user.id).delete(synchronize_session=False)
    for model in (models.PaymentMethod, models.Document, models.AppRating):
        db.query(model).filter(model.user_id == user.id).delete(synchronize_session=False)
    db.query(models.Message).filter(models.Message.sender_id == user.id).delete(synchronize_session=False)
    counts["notifications"] += db.query(models.Notification).filter(
        models.Notification.user_id == user.id).delete(synchronize_session=False)

    # Other people's notifications that mention this person by full name.
    if user.name and len(user.name.strip()) >= 5:
        like = f"%{user.name.strip()}%"
        counts["notifications"] += db.query(models.Notification).filter(
            or_(models.Notification.title.ilike(like), models.Notification.body.ilike(like))
        ).delete(synchronize_session=False)

    db.query(models.User).filter(models.User.id == user.id).delete(synchronize_session=False)
    return counts


def find_demo_farmer(db: Session):
    u = db.query(models.User).filter(models.User.email == DEMO_FARMER_EMAIL).first()
    if not u:
        return None
    if (u.name or "").strip().lower() in DEMO_FARMER_NAMES or (u.username or "").lower() in DEMO_FARMER_USERNAMES:
        return u
    return None


def purge_demo_farmer(db: Session) -> dict | None:
    """Remove the old seeded demo farmer if present. Safe to run on every start:
    once she is gone it does nothing. Set AGRILINK_PURGE_DEMO_FARMER=0 to skip."""
    if os.getenv("AGRILINK_PURGE_DEMO_FARMER", "1") in ("0", "false", "off"):
        return None
    u = find_demo_farmer(db)
    if not u:
        return None
    counts = purge_user(db, u)
    db.commit()
    return counts
