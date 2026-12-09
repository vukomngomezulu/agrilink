"""Buyer reports of wrong listing photos (v0.9.3).

We can't stop a farmer uploading a misleading photo (the in-browser photo check
only catches obvious mismatches), so buyers can report one:

  * one open report per buyer per listing, at most REPORTS_PER_DAY a day
  * a report from a buyer who actually RECEIVED that product counts double
  * once the open reports reach IMAGE_REPORT_HIDE_WEIGHT (default 3) the photo is
    hidden from the marketplace ("Photo under review") - the listing stays on sale
  * the farmer is told on the first report and again when the photo is hidden,
    and can upload a replacement, which closes the reports and shows it again
  * an admin reviews every reported photo: dismiss (photo shown again) or
    uphold (photo stays hidden until replaced); removing the whole listing is the
    existing moderation action
"""
import os
from datetime import timedelta

from sqlalchemy.orm import Session

from . import models
from .auth import utcnow
from .notify import notify

REASON_LABEL = {
    "wrong_product": "shows a different product",
    "stock_photo": "is a stock/internet photo, not the real item",
    "quality_misleading": "makes the quality look better than it is",
    "inappropriate": "is inappropriate or offensive",
    "other": "other problem",
}
REPORTS_PER_DAY = 10


def hide_weight() -> int:
    try:
        return max(1, int(os.getenv("IMAGE_REPORT_HIDE_WEIGHT", 3)))
    except ValueError:
        return 3


def open_reports(db: Session, product_id: str):
    return db.query(models.ImageReport).filter(models.ImageReport.product_id == product_id,
                                               models.ImageReport.status == "open").all()


def weight(reports) -> int:
    return sum(2 if r.verified_purchase else 1 for r in reports)


def _admins(db: Session):
    return db.query(models.User).filter(models.User.role == "admin").all()


def file_report(db: Session, product: models.Product, buyer: models.User, reason: str, note: str | None) -> dict:
    """Record a report; raises ValueError with a message the buyer can read."""
    if not (product.image_path or product.image_data):
        raise ValueError("This listing has no photo to report")
    existing = db.query(models.ImageReport).filter(models.ImageReport.product_id == product.id,
                                                   models.ImageReport.reporter_id == buyer.id,
                                                   models.ImageReport.status == "open").first()
    if existing:
        raise ValueError("You've already reported this photo - an administrator will review it")
    today = db.query(models.ImageReport).filter(models.ImageReport.reporter_id == buyer.id,
                                                models.ImageReport.created_at >= utcnow() - timedelta(days=1)).count()
    if today >= REPORTS_PER_DAY:
        raise ValueError("You've sent a lot of photo reports today - please try again tomorrow")
    received = db.query(models.Order).filter(models.Order.buyer_id == buyer.id, models.Order.product_id == product.id,
                                             models.Order.status.in_(["delivered", "returned", "return_requested"])).first()
    rep = models.ImageReport(product_id=product.id, reporter_id=buyer.id, reason=reason, note=note,
                             verified_purchase=bool(received))
    db.add(rep)
    db.flush()

    reports = open_reports(db, product.id)
    w = weight(reports)
    label = REASON_LABEL.get(reason, reason)
    just_hidden = False
    if len(reports) == 1:
        notify(db, product.farmer_id, "moderation", f"A buyer reported the photo of \"{product.name}\"",
               f"A buyer says the photo {label}. If it isn't a real photo of what you are selling, "
               "upload a new one under My listings → Change photo. Repeated reports hide the photo.")
    if not product.image_hidden and w >= hide_weight():
        product.image_hidden = True
        product.image_hidden_at = utcnow()
        just_hidden = True
        notify(db, product.farmer_id, "moderation", f"Photo hidden: \"{product.name}\"",
               f"{len(reports)} buyers reported that the photo of \"{product.name}\" doesn't show what you're selling, "
               "so it's hidden from the marketplace for now. Your listing is still on sale. Upload a real photo of "
               "the item under My listings → Change photo to show it again.")
        for a in _admins(db):
            notify(db, a.id, "moderation", "Photo hidden after buyer reports",
                   f"\"{product.name}\" - {len(reports)} reports. Review it under Photo reports.")
    return {"ok": True, "hidden": bool(product.image_hidden), "just_hidden": just_hidden,
            "reports": len(reports), "verified_purchase": bool(received)}


def close_reports(db: Session, product: models.Product, status: str, admin: models.User | None = None):
    now = utcnow()
    for r in open_reports(db, product.id):
        r.status = status
        r.reviewed_at = now
        r.reviewed_by = admin.id if admin else None


def replaced(db: Session, product: models.Product):
    """The farmer uploaded a new photo: close the reports and show it again."""
    reports = open_reports(db, product.id)
    reporter_ids = {r.reporter_id for r in reports}
    close_reports(db, product, "replaced")
    product.image_hidden = False
    product.image_hidden_at = None
    product.image_updated_at = utcnow()
    for rid in reporter_ids:
        notify(db, rid, "order_update", "Photo updated",
               f"The farmer has uploaded a new photo for \"{product.name}\" after your report. Thank you.")
