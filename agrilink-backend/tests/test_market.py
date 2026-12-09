import pytest
"""Tests for the transparent reference-price suggestion (replaces the ML model).

Behavioural assertions a farmer would notice, not exact Rand values.
"""
from app import market


def test_suggestion_is_positive_and_explainable():
    s = market.suggest(category="Vegetables", name="Spinach Bunches", zone="Ulundi", quality_score=75)
    assert s["suggested_price_zar"] > 0
    assert s["method"] == "freshness_reference"
    assert s["reference_price_zar"] > 0 and s["source"]


def test_stale_produce_cheaper_than_fresh():
    """The exact regression the old ML model got wrong: stale must be < fresh."""
    fresh = market.suggest(category="Vegetables", name="Spinach Bunches", zone="Eshowe", quality_score=80, freshness=1.0)
    stale = market.suggest(category="Vegetables", name="Spinach Bunches", zone="Eshowe", quality_score=80, freshness=0.1)
    assert stale["suggested_price_zar"] < fresh["suggested_price_zar"]


def test_livestock_priced_far_above_vegetables():
    cow = market.suggest(category="Livestock", livestock_type="Cattle", breed="Nguni", age_months=30, zone="Ulundi")
    spinach = market.suggest(category="Vegetables", name="Spinach Bunches", zone="Ulundi")
    assert cow["suggested_price_zar"] > 50 * spinach["suggested_price_zar"]


def test_livestock_does_not_decay_with_freshness():
    young = market.suggest(category="Livestock", livestock_type="Cattle", age_months=30, zone="Ulundi", freshness=0.1)
    assert young["freshness_factor"] == 1.0


def test_higher_demand_raises_price():
    lo = market.suggest(category="Fruits", name="Bananas", zone="Ulundi", demand_factor=0.6)
    hi = market.suggest(category="Fruits", name="Bananas", zone="Ulundi", demand_factor=1.4)
    assert hi["suggested_price_zar"] > lo["suggested_price_zar"]


def test_market_price_is_dated_durban_observation_and_locked():
    m = market.market_price("Vegetables", name="Tomatoes", zone="Ulundi")
    assert m["market_price"] == 12.38
    assert m["reference_date"] == "2026-11-03"
    assert m["observed"] is True and m["advisory_only"] is False
    assert m["min_price"] == round(m["market_price"] * .8, 2)
    assert m["max_price"] == round(m["market_price"] * 1.2, 2)
    assert m["source_url"].startswith("https://")
    # The same limits apply in the backend, even if the UI is bypassed.
    with pytest.raises(ValueError, match="within 20%"):
        market.check_price(4, category="Vegetables", name="Tomatoes", zone="Ulundi")
    with pytest.raises(ValueError, match="within 20%"):
        market.check_price(30, category="Vegetables", name="Tomatoes", zone="Ulundi")
    market.check_price(12.38, category="Vegetables", name="Tomatoes", zone="Ulundi")
    with pytest.raises(ValueError):
        market.check_price(0, category="Vegetables", name="Tomatoes", zone="Ulundi")


def test_unverified_products_never_masquerade_as_observed():
    seeds = market.market_price("Seeds", name="Maize Seed", zone="Ulundi")
    mangoes = market.market_price("Fruits", name="Mangoes", zone="Ulundi")
    for result in (seeds, mangoes):
        assert result["observed"] is False
        assert result["stale"] is True
        assert result["advisory_only"] is False


def test_examples_now_use_per_kg_durban_reference():
    for category, name, expected in (
        ("Vegetables", "Potatoes", 6.57),
        ("Vegetables", "Cabbage", 3.26),
        ("Vegetables", "Carrots", 4.88),
        ("Fruits", "Bananas", 7.04),
    ):
        assert market.market_price(category, name=name, zone="Richards Bay")["market_price"] == expected


def test_spinach_unit_note_prevents_bunch_mispricing():
    result = market.market_price("Vegetables", name="Spinach Bunches", zone="Eshowe")
    assert result["unit"] == "kg"
    assert "not per bunch" in result["note"]


def test_every_catalog_name_has_a_reference_price():
    from app import catalog
    for cat, names in catalog.PRODUCE_NAMES.items():
        table = market.SEED_REFERENCE if cat == "Seeds" else market.CROP_REFERENCE
        assert all(n in table for n in names), cat


def test_operator_csv_can_update_the_band(monkeypatch, tmp_path):
    csv_file = tmp_path / 'market_prices.csv'
    csv_file.write_text('category,name,price_per_kg_zar,as_of,source,source_url,note\nVegetables,Potatoes,8.00,2026-11-05,Operator estimate (unverified),,Manual rate\n')
    monkeypatch.setenv('AGRILINK_MARKET_PRICES_CSV', str(csv_file))
    market._observed_prices.cache_clear()
    try:
        result = market.market_price('Vegetables', name='Potatoes', zone='Empangeni')
        assert (result['market_price'], result['min_price'], result['max_price']) == (8.00, 6.40, 9.60)
        assert result['observed'] is False
        market.check_price(9.6, category='Vegetables', name='Potatoes', zone='Empangeni')
        with pytest.raises(ValueError, match='within 20%'):
            market.check_price(10, category='Vegetables', name='Potatoes', zone='Empangeni')
    finally:
        market._observed_prices.cache_clear()


def test_livestock_csv_per_kg_updates_whole_animal(monkeypatch, tmp_path):
    csv_file = tmp_path / 'market_prices.csv'
    csv_file.write_text('category,name,price_per_kg_zar,as_of,source,source_url,note\nLivestock,Cattle,50.00,2026-11-05,Operator estimate (unverified),,Live kg\n')
    monkeypatch.setenv('AGRILINK_MARKET_PRICES_CSV', str(csv_file))
    market._observed_prices.cache_clear()
    try:
        result = market.market_price('Livestock', livestock_type='Cattle', breed='Nguni', age_months=30, zone='Empangeni')
        assert result['market_price'] == round(450 * 50 * 1.15, 2)
        with pytest.raises(ValueError, match='within 20%'):
            market.check_price(result['max_price'] + 100, category='Livestock', livestock_type='Cattle', breed='Nguni', age_months=30, zone='Empangeni')
    finally:
        market._observed_prices.cache_clear()
