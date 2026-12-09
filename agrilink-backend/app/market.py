"""
Transparent reference-price suggestion (replaces the earlier trained ML model).

WHY THIS INSTEAD OF A TRAINED MODEL
-----------------------------------
There is no public, free, item-level feed of small-scale KZN village-market
prices to train a model on (SAFEX is bulk grain futures per tonne; DALRRD/Absa
AgriTrends publish aggregate reports, not row-level data). A model trained on
synthetically generated data can't be defended as "learned from real sales".

AgriLink uses per-kilogram dated Durban WHOLESALE observations when available.
They are snapshots, not live quotations and not necessarily farm-gate prices.
Unsupported products retain clearly marked, unverified starting estimates.
There is no evidence-backed regional price factor, so all zones use 1.0.

The +/-20% selling-price limit is MANDATORY and enforced on the API.
Only project operators can adjust the base references in market_prices.csv.
Farmers cannot list or edit a product outside the permitted range.

Edit market_prices.csv in the project root and restart the API. Docker
Compose mounts this file read-only into the API container. CSV rows may cover
Vegetables, Fruits, Seeds and Livestock (livestock value is R/kg live weight).
Each row contains category,name,price_per_kg_zar,as_of,source,source_url,note.
"""
from datetime import date
from functools import lru_cache
from pathlib import Path
import csv
import math
import os

# Update these two when you refresh the reference figures.
REFERENCE_DATE = "2026-09"
REFERENCE_SOURCE = ("Unverified illustrative AgriLink estimate; not a current market quote. "
                    "Verify locally before setting a selling price.")

# FALLBACK ONLY: rough unverified ZAR/kg of produce where no observed record exists.
CROP_REFERENCE = {
    # Vegetables
    "Spinach Bunches": 30, "Cabbage": 12, "Tomatoes": 20, "Onions": 14,
    "Potatoes": 16, "Carrots": 15, "Butternut Squash": 18, "Sweet Potatoes": 17,
    "Green Beans": 28, "Maize (Green Mealies)": 5, "Amadumbe": 22, "Chillies": 45,
    "Lettuce": 14, "Beetroot": 14, "Peppers": 35, "Pumpkin": 10, "Cucumbers": 20,
    "Broccoli": 40, "Cauliflower": 30, "Baby Marrow": 30, "Garlic": 90, "Peas": 45,
    "Mushrooms": 80,
    # Fruits
    "Bananas": 16, "Oranges": 14, "Lemons": 18, "Avocados": 35, "Mangoes": 25,
    "Pineapple": 15, "Apples": 20, "Litchis": 60, "Pawpaw": 18, "Guavas": 20,
    "Strawberries": 70, "Naartjies": 18, "Grapes": 35, "Watermelon": 8, "Peaches": 25,
}
CROP_CATEGORY_DEFAULT = {"Vegetables": 18, "Leafy Greens": 28, "Root Vegetables": 16,
                         "Fruits": 20, "Fruit": 20, "Dairy": 24}
SEED_REFERENCE = {
    "Maize Seed": 65, "Bean Seed": 85, "Sorghum Seed": 55, "Pumpkin Seed": 140,
    "Spinach Seed": 260, "Tomato Seed": 480, "Cabbage Seed": 420, "Sunflower Seed": 70,
}
SEED_CATEGORY_DEFAULT = 120

# Livestock: ZAR per kg live weight x a mature-weight-by-age growth curve.
LIVESTOCK_KG_PRICE = {
    "Cattle": {"per_kg": 40.0, "mature_kg": 450, "months_to_mature": 30},
    "Pigs": {"per_kg": 32.0, "mature_kg": 90, "months_to_mature": 7},
    "Chickens": {"per_kg": 48.0, "mature_kg": 2.2, "months_to_mature": 2.5},
    "Horses": {"per_kg": 25.0, "mature_kg": 400, "months_to_mature": 36},
}
BREED_PREMIUM = {
    "Nguni": 1.15, "Bonsmara": 1.2, "Brahman": 1.1, "Afrikaner": 1.1, "Drakensberger": 1.1,
    "Large White": 1.05, "Landrace": 1.05, "Boschveld": 1.1,
}
ZONE_COST_INDEX = {
    # No current evidence for zone-specific multipliers. Use the Durban
    # wholesale benchmark consistently until regional observations exist.
    "Ulundi": 1.0, "Empangeni": 1.0, "Richards Bay": 1.0,
    "Eshowe": 1.0, "Nongoma": 1.0, "Melmoth": 1.0,
}

_LEAFY = ("spinach", "lettuce", "cabbage", "kale", "morogo", "rape", "broccoli", "cauliflower", "chard")


# Bundled dated snapshot. Optionally replace with an operator-managed CSV
# in the persistent Docker volume; the same columns are required.
_DEFAULT_PRICE_FILE = Path(__file__).with_name("market_prices_durban.csv")


@lru_cache(maxsize=1)
def _observed_prices():
    # Operator-maintained CSV; never writable through the farmer or buyer API.
    path = Path(os.environ.get("AGRILINK_MARKET_PRICES_CSV") or _DEFAULT_PRICE_FILE)
    rows = {}
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                try:
                    category, name = row["category"].strip(), row["name"].strip()
                    valid = ((category in ("Vegetables", "Fruits") and name in CROP_REFERENCE)
                             or (category == "Seeds" and name in SEED_REFERENCE)
                             or (category == "Livestock" and name in LIVESTOCK_KG_PRICE))
                    if not valid:
                        continue
                    value = float(row["price_per_kg_zar"])
                    stamped = date.fromisoformat(row["as_of"])
                    if not (math.isfinite(value) and 0 < value < 10000) or stamped > date.today():
                        continue
                    cleaned = dict(row)
                    cleaned["price_per_kg_zar"] = value
                    # Latest valid row for the same item wins; use one row/item in practice.
                    if (category, name) not in rows or row["as_of"] > rows[(category, name)]["as_of"]:
                        rows[(category, name)] = cleaned
                except (ValueError, KeyError, TypeError):
                    continue
    except (OSError, UnicodeError):
        pass  # older install fallback is still price-locked by check_price
    return rows


def _reference_details(category, name=None, livestock_type=None, breed=None, age_months=None):
    key_name = livestock_type if category == "Livestock" else name
    row = _observed_prices().get((category, key_name))
    if row:
        unit_price = row["price_per_kg_zar"]
        value = (_livestock_reference(livestock_type, breed, age_months, per_kg_override=unit_price)
                 if category == "Livestock" else unit_price)
        stamped = date.fromisoformat(row["as_of"])
        # A source marked as an estimate is NOT presented as a verified market quote.
        verified_source = bool(row.get("source", "").strip()) and not row.get("source", "").lower().startswith("operator estimate")
        return (value, row["as_of"], row.get("source") or "Operator estimate (unverified)",
                row.get("source_url", ""), verified_source,
                (date.today() - stamped).days > 14 or not verified_source,
                row.get("note", ""))
    if category == "Livestock":
        value = _livestock_reference(livestock_type, breed, age_months)
    elif category == "Seeds":
        value = _seed_reference(name)
    else:
        value = _crop_reference(name, category)
    return value, REFERENCE_DATE, REFERENCE_SOURCE, "", False, True, "Fallback estimate; update market_prices.csv"


def _crop_reference(name, category):
    if name and name in CROP_REFERENCE:
        return CROP_REFERENCE[name]
    return CROP_CATEGORY_DEFAULT.get(category, 18)


def _seed_reference(name):
    return SEED_REFERENCE.get(name, SEED_CATEGORY_DEFAULT)


def _livestock_reference(livestock_type, breed, age_months, per_kg_override=None):
    spec = LIVESTOCK_KG_PRICE.get(livestock_type, {"per_kg": 35.0, "mature_kg": 100, "months_to_mature": 12})
    months = age_months if age_months and age_months > 0 else spec["months_to_mature"]
    growth = min(1.0, 0.25 + 0.75 * months / spec["months_to_mature"])
    price = spec["mature_kg"] * growth * (per_kg_override if per_kg_override is not None else spec["per_kg"])
    if breed and breed in BREED_PREMIUM:
        price *= BREED_PREMIUM[breed]
    return price


def reference_unit_price(category, name=None, livestock_type=None, breed=None, age_months=None):
    return _reference_details(category, name, livestock_type, breed, age_months)[0]


# Mandatory price limit enforced on both product creation and updates.
PRICE_BAND = 0.20


def market_price(category, name=None, zone=None, livestock_type=None, breed=None, age_months=None) -> dict:
    """Operator-controlled market reference; +/-20% is mandatory.
    Wholesale observations may differ from retail or farm-gate prices."""
    ref, ref_date, ref_source, source_url, observed, stale, note = _reference_details(
        category, name, livestock_type, breed, age_months)
    zci = ZONE_COST_INDEX.get(zone, 1.0)
    price = round(max(1.0, ref * zci), 2)
    return {
        "market_price": price,
        "min_price": round(price * (1 - PRICE_BAND), 2),
        "max_price": round(price * (1 + PRICE_BAND), 2),
        "band_pct": int(PRICE_BAND * 100),
        "reference_price": round(ref, 2),
        "zone_cost_index": zci,
        "unit": "animal" if category == "Livestock" else "kg",
        "reference_date": ref_date,
        "source": ref_source,
        "source_url": source_url,
        "observed": observed,
        "stale": stale,
        "note": note,
        "advisory_only": False,
    }


def check_price(price: float, **kw) -> dict:
    """Reject prices outside the operator-controlled +/-20% reference band."""
    if not math.isfinite(price) or price <= 0:
        raise ValueError("Price must be more than R0")
    reference = market_price(**kw)
    minimum, maximum = reference["min_price"], reference["max_price"]
    if not (minimum - 1e-9 <= price <= maximum + 1e-9):
        raise ValueError(
            f"Price must be within 20% of the market reference: R{minimum:.2f} to R{maximum:.2f} "
            f"(reference R{reference['market_price']:.2f})."
        )
    return reference


def suggest(*, category, name=None, zone, demand_factor=0.85, quality_score=None,
           freshness=1.0, livestock_type=None, breed=None, age_months=None):
    """Return a transparent suggested price (ZAR) plus the breakdown behind it."""
    ref, ref_date, ref_source, source_url, observed, stale, note = _reference_details(
        category, name, livestock_type, breed, age_months)
    zci = ZONE_COST_INDEX.get(zone, 1.0)
    quality_factor = 1.0 if quality_score is None else (0.6 + 0.4 * (max(0.0, min(100.0, quality_score)) / 100))
    perishable = category not in ("Livestock", "Seeds")
    freshness_factor = (0.55 + 0.45 * max(0.0, min(1.0, freshness))) if perishable else 1.0
    suggested = ref * demand_factor * zci * quality_factor * freshness_factor
    return {
        "suggested_price_zar": round(max(1.0, suggested), 2),
        "reference_price_zar": round(ref, 2),
        "zone_cost_index": zci,
        "quality_factor": round(quality_factor, 3),
        "freshness_factor": round(freshness_factor, 3),
        "method": "freshness_reference",
        "reference_date": ref_date,
        "source": ref_source,
        "source_url": source_url,
        "observed": observed,
        "stale": stale,
        "note": note,
    }


def status():
    n_items = len(CROP_REFERENCE) + len(SEED_REFERENCE) + len(LIVESTOCK_KG_PRICE)
    return {
        "method": "freshness_reference",
        "reference_date": max((r["as_of"] for r in _observed_prices().values()), default=REFERENCE_DATE),
        "source": "Operator-edited project CSV: dated wholesale observations + unverified estimates",
        "observed_items": sum(1 for r in _observed_prices().values() if not r.get("source", "").lower().startswith("operator estimate")),
        "observed_latest_date": max((r["as_of"] for r in _observed_prices().values()), default=None),
        "items_covered": n_items,
        "zones_covered": len(ZONE_COST_INDEX),
        "note": "Operator-maintained references; strict +/-20% listing-price restriction.",
    }
