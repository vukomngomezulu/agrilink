from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.get("/{farmer_id}/reviews")
def farmer_reviews(farmer_id: str, db: Session = Depends(get_db)):
    """Real reviews buyers left after a delivered order (see POST
    /orders/rate) — a star value plus an optional free-text comment, tied
    to the product they actually bought. Newest first, capped at 30 so the
    page stays light."""
    rows = (
        db.query(models.TrustRating, models.Order, models.User, models.Product)
        .join(models.Order, models.TrustRating.order_id == models.Order.id)
        .join(models.User, models.Order.buyer_id == models.User.id)
        .join(models.Product, models.Order.product_id == models.Product.id)
        .filter(models.TrustRating.subject_id == farmer_id)
        .order_by(models.TrustRating.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": rating.id,
            "value": rating.value,
            "comment": rating.comment,
            "buyer_name": buyer.name,
            "product_name": product.name,
            "created_at": rating.created_at.isoformat(),
        }
        for rating, order, buyer, product in rows
    ]


# ---------------------------------------------------------------- farmer-only
from datetime import datetime, timedelta   # noqa: E402
from collections import Counter            # noqa: E402
from fastapi import HTTPException          # noqa: E402
from sqlalchemy import func                # noqa: E402
from ..auth import utcnow

from .. import auth, engine                # noqa: E402


@router.get("/me/stats")
def my_stats(user: models.User = Depends(auth.require_role("farmer")), db: Session = Depends(get_db)):
    """Numbers for the farmer's Statistics screen and weekly summary."""
    orders = db.query(models.Order).filter(models.Order.farmer_id == user.id).all()
    by_status = Counter(o.status for o in orders)
    revenue = sum(o.price for o in orders if o.status == "delivered")
    now = utcnow()
    weeks = []
    for i in range(7, -1, -1):
        start = now - timedelta(days=7 * (i + 1))
        end = now - timedelta(days=7 * i)
        total = sum(o.price for o in orders if o.status == "delivered" and o.delivered_at and start <= o.delivered_at < end)
        weeks.append({"label": end.strftime("%d %b"), "revenue": round(total, 2)})
    per_product = Counter()
    for o in orders:
        if o.status in ("delivered", "accepted", "transit", "pending"):
            p = db.query(models.Product).filter(models.Product.id == o.product_id).first()
            per_product[p.name if p else "?"] += o.price
    avg = db.query(func.avg(models.TrustRating.value), func.count(models.TrustRating.id)) \
        .filter(models.TrustRating.subject_id == user.id).first()
    week_ago = now - timedelta(days=7)
    return {
        "revenue": round(revenue, 2),
        "orders_total": len(orders),
        "orders_by_status": dict(by_status),
        "orders_this_week": len([o for o in orders if o.created_at and o.created_at >= week_ago]),
        "revenue_this_week": round(sum(o.price for o in orders if o.status == "delivered" and o.delivered_at and o.delivered_at >= week_ago), 2),
        "weekly_revenue": weeks,
        "top_products": [{"name": k, "revenue": round(v, 2)} for k, v in per_product.most_common(5)],
        "rating_avg": round(avg[0], 1) if avg and avg[0] is not None else None,
        "rating_count": avg[1] if avg else 0,
        "active_listings": db.query(models.Product).filter(models.Product.farmer_id == user.id, models.Product.active == True).count(),  # noqa: E712
    }


@router.get("/me/demand")
def on_demand(user: models.User = Depends(auth.require_role("farmer")), db: Session = Depends(get_db)):
    """'On demand products': what buyers have actually been ordering over the
    last 30 days across the marketplace, most-ordered first."""
    since = utcnow() - timedelta(days=30)
    counts = Counter()
    for o in db.query(models.Order).filter(models.Order.created_at >= since, models.Order.status != "cancelled").all():
        p = db.query(models.Product).filter(models.Product.id == o.product_id).first()
        if p:
            counts[(p.name, engine.top_category(p.category))] += 1
    return [{"name": n, "category": c, "orders": k} for (n, c), k in counts.most_common(6)]
