from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas, auth, engine, catalog, market, images, image_reports
from ..auth import utcnow
from ..database import get_db

router = APIRouter(prefix="/products", tags=["products"])


def _farmer_rating(db: Session, farmer_id: str) -> tuple:
    """Real average + count from TrustRatings buyers have actually left for
    this farmer (see POST /orders/rate) — not a placeholder number."""
    row = db.query(func.avg(models.TrustRating.value), func.count(models.TrustRating.id)) \
        .filter(models.TrustRating.subject_id == farmer_id).first()
    avg, count = row if row else (None, 0)
    return (round(avg, 1) if avg is not None else None, count or 0)


def _product_rating(db: Session, product_id: str) -> tuple:
    row = db.query(func.avg(models.ProductRating.value), func.count(models.ProductRating.id)) \
        .filter(models.ProductRating.product_id == product_id).first()
    avg, count = row if row else (None, 0)
    return (round(avg, 1) if avg is not None else None, count or 0)


def _serialize(db: Session, p: models.Product, farmer_name: Optional[str], farmer_verified: bool = False,
               inline_image: bool = True, owner_view: bool = False) -> dict:
    """inline_image=False (used by the public list) omits the base64 blob and
    instead points at GET /products/{id}/image, so a listing page with photos
    doesn't ship megabytes of base64 in one unpaginated JSON response."""
    computed = engine.compute_product(db, p)
    check = engine.price_plausibility(p.base_price, p.quality_score)
    rating_avg, rating_count = _farmer_rating(db, p.farmer_id)
    prod_avg, prod_count = _product_rating(db, p.id)
    owner = db.query(models.User.username).filter(models.User.id == p.farmer_id).first()
    has_image = bool(p.image_path or p.image_data)
    # A photo hidden after buyer reports isn't shown to buyers; the farmer still sees it.
    show_image = has_image and (owner_view or not p.image_hidden)
    version = int(p.image_updated_at.timestamp()) if p.image_updated_at else 0
    return {
        "farmer_username": owner[0] if owner else None,
        "harvested_at": p.harvest_ts.isoformat() if p.harvest_ts else None,
        "top_category": engine.top_category(p.category),
        "id": p.id, "name": p.name, "category": p.category, "base_price": p.base_price,
        "zone": p.zone, "farmer_id": p.farmer_id, "farmer_name": farmer_name,
        "quality_score": p.quality_score,
        # Inline base64 only for legacy rows that still have it; new rows are served by URL.
        "image_base64": (p.image_data if (inline_image and not p.image_path and show_image) else None),
        "image_url": (f"/products/{p.id}/image" + (f"?v={version}" if version else "") if show_image else None),
        "image_hidden": bool(p.image_hidden),
        "open_image_reports": (len(image_reports.open_reports(db, p.id)) if owner_view else None),
        "price_check_label": check.get("label"), "price_check_message": check.get("message"),
        "livestock_type": p.livestock_type, "breed": p.breed, "age_months": p.age_months, "weight_kg": p.weight_kg,
        "active": p.active, "quantity": p.quantity, "farmer_rating_avg": rating_avg, "farmer_rating_count": rating_count,
        "product_rating_avg": prod_avg, "product_rating_count": prod_count,
        "farmer_verified": farmer_verified,
        **computed,
    }


_STOP = {"i", "want", "need", "some", "show", "me", "find", "search", "for", "buy", "get", "please", "the", "a", "an",
         "in", "at", "near", "from", "of", "any", "fresh", "cheap", "cheapest", "looking", "to", "and", "with", "is", "are",
         "ngifuna", "ngicela", "funa", "khombisa", "e", "ku"}


def _stem(w: str) -> str:
    """Very small English singulariser: tomatoes->tomato, berries->berry, cabbages->cabbage."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("oes"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def search_terms(q: str) -> list[str]:
    import re
    words = [w for w in re.findall(r"[a-z0-9']+", (q or "").lower()) if w not in _STOP]
    return [_stem(w) for w in words][:6] or ([q.strip().lower()] if q.strip() else [])


@router.get("", response_model=list[schemas.ProductOut])
def list_products(
    category: Optional[str] = None,
    zone: Optional[str] = None,
    livestock_type: Optional[str] = None,
    q: Optional[str] = Query(default=None, max_length=80, description="free-text name search"),
    sort: str = Query(default="newest", pattern="^(newest|price_asc|price_desc|name)$"),
    limit: int = Query(default=60, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Public marketplace listing. Only listings from VERIFIED farmers are
    shown (SRS: a farmer's listings are hidden until an admin verifies them).
    Server-side name search + sort, paginated, photos referenced by URL."""
    verified_ids = {u.id for u in db.query(models.User.id)
                    .filter(models.User.role == "farmer", models.User.verified == "verified")}
    query = db.query(models.Product).filter(models.Product.active == True)  # noqa: E712
    query = query.filter(models.Product.farmer_id.in_(verified_ids)) if verified_ids else query.filter(False)
    off = engine.inactive_zones(db)
    if off:
        query = query.filter(~models.Product.zone.in_(off))   # admin switched that zone off
    if category:
        query = query.filter(models.Product.category.in_(engine.category_values(category)))
    if zone:
        query = query.filter(models.Product.zone == zone)
    if livestock_type:
        query = query.filter(models.Product.livestock_type == livestock_type)
    if q:
        # Every word must match somewhere (name, category, breed, animal type or
        # zone), and plural / singular forms both match - so a spoken query like
        # "fresh tomatoes in Eshowe" finds "Tomato" listings in Eshowe.
        from sqlalchemy import or_
        for term in search_terms(q):
            like = f"%{term}%"
            query = query.filter(or_(models.Product.name.ilike(like), models.Product.category.ilike(like),
                                     models.Product.breed.ilike(like), models.Product.livestock_type.ilike(like),
                                     models.Product.zone.ilike(like)))
    order = {
        "newest": models.Product.harvest_ts.desc(),
        "price_asc": models.Product.base_price.asc(),
        "price_desc": models.Product.base_price.desc(),
        "name": models.Product.name.asc(),
    }[sort]
    products = query.order_by(order).offset(offset).limit(limit).all()
    # One query for the farmer names instead of one per product (was N+1).
    fids = {p.farmer_id for p in products}
    fmap = {u.id: u for u in db.query(models.User).filter(models.User.id.in_(fids))} if fids else {}
    out = []
    for p in products:
        farmer = fmap.get(p.farmer_id)
        out.append(_serialize(db, p, farmer.name if farmer else None, True, inline_image=False))
    return out


@router.get("/{product_id}/image")
def product_image(product_id: str, thumb: bool = False, v: Optional[int] = None, db: Session = Depends(get_db)):
    """Serve one listing's photo (optionally the thumbnail) from disk, so it
    isn't inlined into the marketplace JSON. Falls back to any legacy base64 on
    the row. Images aren't secret, so this is unauthenticated."""
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(404, "No image")
    if p.image_path:
        path = p.thumb_path if (thumb and p.thumb_path) else p.image_path
        raw = images.read_bytes(path)
        if raw is not None:
            mime = "image/jpeg" if path.endswith((".jpg", ".jpeg")) or thumb else (p.image_mime or "image/jpeg")
            # Photos only change through PUT /products/{id}/photo, which bumps ?v=,
            # so the browser can keep them for a while - no re-download on every page.
            return Response(content=raw, media_type=mime, headers={"Cache-Control": "public, max-age=3600"})
    if p.image_data and p.image_data.startswith("data:") and ";base64," in p.image_data:
        import base64
        header, b64 = p.image_data.split(";base64,", 1)
        try:
            return Response(content=base64.b64decode(b64), media_type=header[5:] or "image/jpeg")
        except Exception:
            pass
    raise HTTPException(404, "No image")


def _check_band(price, category, name, zone, livestock_type=None, breed=None, age_months=None):
    try:
        market.check_price(price, category=category, name=name, zone=zone,
                           livestock_type=livestock_type, breed=breed, age_months=age_months)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("", response_model=schemas.ProductOut)
def create_product(
    payload: schemas.ProductCreate,
    user: models.User = Depends(auth.require_role("farmer")),
    db: Session = Depends(get_db),
):
    # name / livestock type / breed are validated (and the livestock name built) in schemas.ProductCreate
    if user.verified == "flagged":
        raise HTTPException(403, f"Your account has been flagged by an administrator, so you can't add listings: {user.verification_note or ''}".rstrip(": "))
    if user.verified != "verified":
        raise HTTPException(403, "Your account must be verified before you can publish listings")
    if not engine.zone_active(db, payload.zone):
        raise HTTPException(400, f"{payload.zone} is not currently active in the marketplace")
    _check_band(payload.base_price, payload.category, payload.name, payload.zone,
                payload.livestock_type, payload.breed, payload.age_months)
    harvest_ts = utcnow() - timedelta(hours=payload.hours_since_harvest)
    # Decode the uploaded image once to files on disk; don't store base64 in the DB.
    img_path, thumb_path, img_mime = images.save_data_url(payload.image_base64)
    if not img_path:
        raise HTTPException(400, "That photo couldn't be read - upload a JPG, PNG or WEBP image")
    product = models.Product(
        farmer_id=user.id, name=payload.name, category=payload.category,
        base_price=payload.base_price, harvest_ts=harvest_ts,
        # demand factor is fixed at 1.0: the farmer's price (within +/-20% of
        # market) is what buyers pay, less the automatic freshness discount
        storage_mult=payload.storage_mult, demand_factor=1.0, zone=payload.zone,
        image_check=payload.image_check,
        quantity=payload.quantity if payload.quantity and payload.quantity > 0 else 1.0,
        quality_score=payload.quality_score,
        image_path=img_path, thumb_path=thumb_path, image_mime=img_mime,
        livestock_type=payload.livestock_type, breed=payload.breed, age_months=payload.age_months, weight_kg=payload.weight_kg,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return _serialize(db, product, user.name, user.verified == "verified")


@router.get("/mine", response_model=list[schemas.ProductOut])
def my_products(
    user: models.User = Depends(auth.require_role("farmer")),
    db: Session = Depends(get_db),
):
    products = db.query(models.Product).filter(models.Product.farmer_id == user.id).all()
    return [_serialize(db, p, user.name, user.verified == "verified", owner_view=True) for p in products]


@router.put("/{product_id}", response_model=schemas.ProductOut)
def update_product(
    product_id: str,
    payload: schemas.ProductUpdate,
    user: models.User = Depends(auth.require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Edit one of the current farmer's own listings. Only fields the farmer
    can safely change after listing are editable — category, livestock_type
    and harvest time are intentionally left out (changing category/harvest
    time after the fact would corrupt the freshness/price history)."""
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    if product.farmer_id != user.id:
        raise HTTPException(403, "You can only edit your own listings")

    data = payload.model_dump(exclude_unset=True)
    # A farmer can't relist something an admin removed for moderation.
    if product.admin_removed and data.get("active") is True:
        raise HTTPException(403, "This listing was removed by an administrator and can't be relisted")
    # Can't move a listing into a zone the admin has switched off.
    if data.get("zone") is not None and not engine.zone_active(db, data["zone"]):
        raise HTTPException(400, f"{data['zone']} is not currently active in the marketplace")
    if product.category == "Livestock":
        data.pop("name", None)                      # livestock names are generated, never typed
        if data.get("breed") is not None:
            if data["breed"] not in catalog.LIVESTOCK_BREEDS.get(product.livestock_type, []):
                raise HTTPException(400, f"Choose a breed from the list for {product.livestock_type}")
            product.name = catalog.livestock_display_name(product.livestock_type, data["breed"])
    else:
        data.pop("breed", None)                     # breed only applies to livestock
        if data.get("name") is not None:
            data["name"] = data["name"].strip()
            if not catalog.is_allowed_name(engine.top_category(product.category), data["name"]):
                raise HTTPException(400, f"Choose a name from the {engine.top_category(product.category)} list")
    # Always enforce the +/-20% rule when price or reference inputs change.
    if any(data.get(k) is not None for k in ("base_price", "name", "zone", "breed", "age_months")):
        _check_band(data.get("base_price") or product.base_price, engine.top_category(product.category),
                    data.get("name") or product.name, data.get("zone") or product.zone, product.livestock_type,
                    data.get("breed") or product.breed,
                    data["age_months"] if data.get("age_months") is not None else product.age_months)
    for field in ("name", "base_price", "storage_mult", "zone", "active", "quantity", "breed", "age_months", "weight_kg"):
        if field in data and data[field] is not None:
            setattr(product, field, data[field])

    db.commit()
    db.refresh(product)
    return _serialize(db, product, user.name, user.verified == "verified")


@router.delete("/{product_id}")
def delete_product(
    product_id: str,
    user: models.User = Depends(auth.require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Removes a listing from the marketplace. This is a soft delete
    (active=False) rather than a row delete, since existing orders keep a
    foreign key to this product and deleting the row would break their
    order history. The listing simply stops appearing to buyers and can be
    relisted later via PUT .../active=true."""
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    if product.farmer_id != user.id:
        raise HTTPException(403, "You can only remove your own listings")
    product.active = False
    db.commit()
    return {"ok": True}


@router.get("/preview")
def price_preview(
    category: schemas.Category, zone: schemas.Zone,
    base_price: float = Query(gt=0, le=1_000_000),
    hours_since_harvest: float = Query(ge=0, le=24 * 365),
    storage_mult: float = Query(ge=0.1, le=3.0),
    db: Session = Depends(get_db),
):
    """What buyers would pay right now for a given base price (freshness discount only)."""
    if not engine.is_perishable(category):
        return {"freshness": 1.0, "price": round(base_price, 2)}
    f = engine.freshness_score(db, category, hours_since_harvest, storage_mult, zone)
    price = engine.suggested_price(base_price, f, 1.0)
    return {"freshness": round(f, 4), "price": round(price, 2)}


@router.get("/livestock-types")
def livestock_types():
    return engine.LIVESTOCK_TYPES


@router.get("/livestock-breeds")
def livestock_breeds():
    """Breed choices per livestock type - the farmer app builds its dropdown from this."""
    return catalog.LIVESTOCK_BREEDS


@router.get("/catalog")
def product_catalog():
    """The names a farmer may list under each category, plus livestock breeds."""
    return {"produce": catalog.PRODUCE_NAMES, "livestock_types": catalog.LIVESTOCK_TYPES,
            "livestock_breeds": catalog.LIVESTOCK_BREEDS}


@router.get("/market-price", response_model=schemas.MarketPriceOut)
def market_price(category: schemas.ListingCategory, zone: schemas.Zone,
                 name: Optional[str] = Query(default=None, max_length=80),
                 livestock_type: Optional[schemas.LivestockType] = None,
                 breed: Optional[str] = Query(default=None, max_length=60),
                 age_months: Optional[float] = Query(default=None, ge=0, le=360),
                 user: models.User = Depends(auth.require_role("farmer", "admin"))):
    """Operator-controlled reference and mandatory +/-20% listing limit."""
    if category != "Livestock" and not catalog.is_allowed_name(category, name or ""):
        raise HTTPException(400, f"Choose a name from the {category} list")
    if category == "Livestock" and not livestock_type:
        raise HTTPException(400, "Choose a livestock type")
    return market.market_price(category, name=name, zone=zone, livestock_type=livestock_type,
                               breed=breed, age_months=age_months)


# ------------------------------------------------------------ photo reports (v0.9.3)
@router.post("/{product_id}/report-image")
def report_image(product_id: str, payload: schemas.ImageReportIn,
                 user: models.User = Depends(auth.require_role("buyer")), db: Session = Depends(get_db)):
    """A buyer reports that a listing's photo doesn't show what is being sold.
    Enough reports hide the photo until the farmer replaces it or an admin
    restores it - see app/image_reports.py."""
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    if product.farmer_id == user.id:
        raise HTTPException(400, "You can't report your own listing")
    try:
        out = image_reports.file_report(db, product, user, payload.reason, payload.note)
    except ValueError as e:
        db.rollback()
        raise HTTPException(400, str(e))
    db.commit()
    return out


@router.put("/{product_id}/photo", response_model=schemas.ProductOut)
def replace_photo(product_id: str, payload: schemas.PhotoUpdate,
                  user: models.User = Depends(auth.require_role("farmer")), db: Session = Depends(get_db)):
    """The farmer uploads a new photo for one of their listings. Closes any open
    buyer reports and shows the photo in the marketplace again."""
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    if product.farmer_id != user.id:
        raise HTTPException(403, "You can only change your own listings")
    if product.admin_removed:
        raise HTTPException(403, "This listing was removed by an administrator")
    img_path, thumb_path, img_mime = images.save_data_url(payload.image_base64)
    if not img_path:
        raise HTTPException(400, "That photo couldn't be read - upload a JPG, PNG or WEBP image")
    old = (product.image_path, product.thumb_path)
    product.image_path, product.thumb_path, product.image_mime = img_path, thumb_path, img_mime
    product.image_data = None
    product.image_check = payload.image_check
    image_reports.replaced(db, product)
    db.commit()
    images.delete(*old)
    db.refresh(product)
    return _serialize(db, product, user.name, user.verified == "verified", owner_view=True)
