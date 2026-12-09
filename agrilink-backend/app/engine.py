"""
Core freshness-aware logistics engine.
Scoped to KZN's six primary small-scale farming zones for this submission.
Expansion to other provinces is planned future work, not built here.
"""
import math
from datetime import datetime
from sqlalchemy.orm import Session
from . import models
from .catalog import LIVESTOCK_TYPES, LIVESTOCK_BREEDS  # noqa: F401  (fixed lists live in catalog.py)

GAS_CONSTANT = 8.314
REF_TEMP_K = 298.15

# The app's four top-level categories are Vegetables, Fruits, Livestock and
# Seeds. "Leafy Greens", "Root Vegetables", "Fruit" and "Dairy" are the older
# finer-grained produce categories - still understood so listings created by
# an earlier build keep working, and they still decay at their own rates.
CATEGORY_HALFLIFE = {
    "Vegetables": 48,
    "Fruits": 48,
    "Leafy Greens": 18,
    "Root Vegetables": 120,
    "Fruit": 48,
    "Dairy": 36,
}
CATEGORY_EA = {
    "Vegetables": 45000,
    "Fruits": 50000,
    "Leafy Greens": 65000,
    "Root Vegetables": 35000,
    "Fruit": 50000,
    "Dairy": 60000,
}
# Live animals and seed stock don't spoil on the Arrhenius curve, so they skip
# the freshness/decay model entirely; price reflects demand (and photo quality).
NON_PERISHABLE = {"Livestock", "Seeds"}
TOP_CATEGORIES = ["Vegetables", "Fruits", "Livestock", "Seeds"]
# What a top-level category matches in the database (old categories included)
CATEGORY_GROUPS = {
    "Vegetables": ["Vegetables", "Leafy Greens", "Root Vegetables"],
    "Fruits": ["Fruits", "Fruit"],
    "Livestock": ["Livestock"],
    "Seeds": ["Seeds"],
}


def is_perishable(category: str) -> bool:
    return category not in NON_PERISHABLE


def category_values(category: str) -> list:
    """All stored category values a filter like 'Vegetables' should match."""
    return CATEGORY_GROUPS.get(category, [category])


def top_category(category: str) -> str:
    for top, members in CATEGORY_GROUPS.items():
        if category in members:
            return top
    return category


def zone_active(db, zone: str) -> bool:
    row = db.query(models.ZoneSetting).filter(models.ZoneSetting.zone == zone).first()
    return True if row is None else bool(row.active)


def inactive_zones(db) -> list:
    return [r.zone for r in db.query(models.ZoneSetting).filter(models.ZoneSetting.active == False).all()]  # noqa: E712


def delivery_distance_km(pickup_zone: str, dropoff_zone) -> float:
    """Road-distance estimate between two pilot zones. Same-zone deliveries
    get a small local minimum so a driver never sees a 0 km trip."""
    if not dropoff_zone:
        return 12.0
    d = dist(pickup_zone, dropoff_zone)
    return float(d if d > 0 else 12)


def driver_payout(distance_km: float, urgency: float) -> float:
    """Base call-out fee + per-km rate + a bonus for spoilage-prone loads."""
    return round(25 + 0.9 * distance_km + urgency * 15, 2)
# Livestock are live animals, not perishable produce - they do not decay on the
# Arrhenius curve. Each subtype exists for filtering/display and future
# condition-specific logic, not spoilage kinetics.
# KZN zones only for this submission - see README for expansion plan
ZONE_TEMP = {
    "Ulundi": 27, "Empangeni": 29, "Richards Bay": 30,
    "Eshowe": 26, "Nongoma": 28, "Melmoth": 25,
}
DIST = {
    "Ulundi": {"Empangeni": 80, "Richards Bay": 95, "Eshowe": 70, "Nongoma": 40, "Melmoth": 55},
    "Empangeni": {"Ulundi": 80, "Richards Bay": 20, "Eshowe": 55, "Nongoma": 100, "Melmoth": 75},
    "Richards Bay": {"Ulundi": 95, "Empangeni": 20, "Eshowe": 70, "Nongoma": 115, "Melmoth": 90},
    "Eshowe": {"Ulundi": 70, "Empangeni": 55, "Richards Bay": 70, "Nongoma": 90, "Melmoth": 35},
    "Nongoma": {"Ulundi": 40, "Empangeni": 100, "Richards Bay": 115, "Eshowe": 90, "Melmoth": 60},
    "Melmoth": {"Ulundi": 55, "Empangeni": 75, "Richards Bay": 90, "Eshowe": 35, "Nongoma": 60},
}


def dist(a: str, b: str) -> float:
    if a == b:
        return 0
    return DIST.get(a, {}).get(b, 50)


# Approximate centroids of the six pilot zones (for live-tracking geofence + ETA).
ZONE_COORDS = {
    "Ulundi": (-28.325, 31.417), "Empangeni": (-28.755, 31.893),
    "Richards Bay": (-28.783, 32.038), "Eshowe": (-28.882, 31.471),
    "Nongoma": (-27.883, 31.650), "Melmoth": (-28.583, 31.400),
}
GEOFENCE_KM = 2.0   # within this of a point counts as "arrived"


def haversine_km(lat1, lng1, lat2, lng2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def zone_distance_from(lat, lng, zone) -> float | None:
    c = ZONE_COORDS.get(zone)
    return haversine_km(lat, lng, c[0], c[1]) if c else None


def live_eta(order, now=None):
    """(earliest, latest) from the driver's CURRENT position to the drop-off
    zone, when we have a live fix for an in-transit order. Falls back to the
    schedule-based estimate_delivery otherwise."""
    from datetime import timedelta
    if order.status == "transit" and order.driver_lat is not None and order.driver_lng is not None:
        c = ZONE_COORDS.get(order.dropoff_zone or order.zone)
        if c:
            now = now or datetime.utcnow()
            km = haversine_km(order.driver_lat, order.driver_lng, c[0], c[1])
            start = now + timedelta(hours=km / AVG_SPEED_KMH, minutes=HANDLING_MIN)
            return start, start + timedelta(minutes=WINDOW_MIN)
    return estimate_delivery(order, now)


def arrhenius_k(category: str, temp_c: float) -> float:
    half_life_ref = CATEGORY_HALFLIFE.get(category, 40)
    ea = CATEGORY_EA.get(category, 45000)
    k0 = math.log(2) / half_life_ref
    a = k0 * math.exp(ea / (GAS_CONSTANT * REF_TEMP_K))
    t = temp_c + 273.15
    return a * math.exp(-ea / (GAS_CONSTANT * t))


def get_recalibration(db: Session, category: str) -> float:
    ratings = db.query(models.FreshnessRating).filter(models.FreshnessRating.category == category).all()
    if len(ratings) < 3:
        return 1.0
    avg = sum(r.value for r in ratings) / len(ratings)
    adjustment = 1 + (3 - avg) * 0.15
    return max(0.6, min(1.6, adjustment))


def freshness_score(db: Session, category: str, hours_age: float, storage_mult: float, zone: str) -> float:
    temp = ZONE_TEMP.get(zone, 27)
    k = arrhenius_k(category, temp)
    recalib = get_recalibration(db, category)
    k_eff = (k * recalib) / storage_mult
    return math.exp(-k_eff * hours_age)


def suggested_price(base_price: float, freshness: float, demand_factor: float) -> float:
    return base_price * (0.55 + 0.45 * freshness) * demand_factor


def price_plausibility(base_price: float, quality_score) -> dict:
    """
    Compares the farmer's declared base price against a quality-adjusted
    reference price derived from the visual quality heuristic. This is a
    pixel-level color/brightness/blemish analysis, not a trained classifier
    - see README for the planned CNN-based extension.
    """
    if quality_score is None:
        return {"label": "not_assessed", "message": "No photo analysed yet."}
    quality_factor = 0.6 + 0.4 * (quality_score / 100)
    fair_price = base_price * quality_factor
    if quality_score >= 80:
        return {"label": "supports_price", "message": "Visual quality supports this price.", "fair_price": round(fair_price, 2)}
    elif quality_score < 45:
        return {"label": "overpriced", "message": "Photo suggests visual quality below the asking price.", "fair_price": round(fair_price, 2)}
    else:
        return {"label": "fair", "message": "Visual quality roughly matches the asking price.", "fair_price": round(fair_price, 2)}


def compute_product(db: Session, product: models.Product) -> dict:
    if not is_perishable(product.category):
        # Live animals / seed stock: no spoilage decay. "Freshness" here
        # represents listing currency (always shown as in good standing)
        # rather than a decaying chemical quantity. Price reflects demand only.
        f = 1.0
        price = round(product.base_price * product.demand_factor, 2)
        return {"freshness": f, "price": price, "band": "fresh"}
    hours_age = (datetime.utcnow() - product.harvest_ts).total_seconds() / 3600
    f = freshness_score(db, product.category, hours_age, product.storage_mult, product.zone)
    price = suggested_price(product.base_price, f, product.demand_factor)
    if f >= 0.75:
        band = "fresh"
    elif f >= 0.5:
        band = "good"
    elif f >= 0.25:
        band = "soon"
    else:
        band = "urgent"
    return {"freshness": round(f, 4), "price": round(price, 2), "band": band}


def trust_score(values: list) -> dict:
    if not values:
        return {"avg": None, "label": "New - not yet rated", "count": 0}
    values = sorted(values)
    median = values[len(values) // 2]
    clipped = [max(median - 1.5, min(median + 1.5, v)) for v in values]
    avg = sum(clipped) / len(clipped)
    rounded = round(avg, 1)
    if rounded >= 4.5:
        label = "Excellent"
    elif rounded >= 3.5:
        label = "Good"
    elif rounded >= 2.5:
        label = "Fair"
    else:
        label = "Needs Improvement"
    return {"avg": rounded, "label": label, "count": len(values)}


def naive_route(stops: list) -> list:
    remaining = list(stops)
    route = [remaining.pop(0)]
    while remaining:
        last = route[-1]
        remaining.sort(key=lambda s: dist(last["zone"], s["zone"]))
        route.append(remaining.pop(0))
    return route


def route_distance(route: list) -> float:
    total = 0
    for i in range(1, len(route)):
        total += dist(route[i - 1]["zone"], route[i]["zone"])
    return total


def urgency_route(stops: list, time_bound_mult: float = 1.5) -> list:
    naive = naive_route(stops)
    bound = route_distance(naive) * time_bound_mult
    remaining = list(stops)
    route = []
    current = None
    cum = 0
    while remaining:
        best_idx, best_score = 0, -math.inf
        for i, s in enumerate(remaining):
            d = dist(current["zone"], s["zone"]) if current else 0
            projected = cum + d
            prox_score = 1 / (1 + d / 40)
            score = s["urgency"] * 0.7 + prox_score * 0.3 - (0.5 if projected > bound else 0)
            if score > best_score:
                best_score, best_idx = score, i
        chosen = remaining.pop(best_idx)
        if current:
            cum += dist(current["zone"], chosen["zone"])
        current = chosen
        route.append(chosen)
    return route


def estimate_spoilage(route: list) -> float:
    cum, loss = 0, 0
    for i, o in enumerate(route):
        if i > 0:
            cum += dist(route[i - 1]["zone"], o["zone"])
        loss += o["urgency"] * (cum / 40)
    return round(loss, 3)


# ---------------------------------------------------------------- delivery ETA
# A buyer-facing *estimate* (not live GPS tracking): time still to wait for the
# farmer and a driver, plus road time at a rural average speed, plus handling.
FARMER_RESPONSE_MIN = 60     # how long we allow for the farmer to approve
DRIVER_WAIT_MIN = 30         # how long we allow for a driver to claim it
AVG_SPEED_KMH = 40.0
HANDLING_MIN = 20            # loading + hand-over
WINDOW_MIN = 45              # width of the window we show the buyer


def estimate_delivery(order, now=None):
    """(earliest, latest) UTC datetimes the buyer can expect the order, or
    None once it is delivered / cancelled / returned."""
    from datetime import timedelta
    now = now or datetime.utcnow()
    if order.status not in ("pending", "accepted", "transit"):
        return None
    distance = order.distance_km if order.distance_km is not None else delivery_distance_km(order.zone, order.dropoff_zone)
    travel = timedelta(hours=distance / AVG_SPEED_KMH, minutes=HANDLING_MIN)
    created = order.created_at or now
    if order.status == "pending":
        start = created + timedelta(minutes=FARMER_RESPONSE_MIN + DRIVER_WAIT_MIN)
    elif order.status == "accepted":
        start = (order.accepted_at or created) + timedelta(minutes=DRIVER_WAIT_MIN)
    else:
        start = order.picked_at or now
    earliest = max(start + travel, now + timedelta(minutes=10))
    return earliest, earliest + timedelta(minutes=WINDOW_MIN)
