"""Single source of truth for the fixed lists the whole system validates
against (zones, categories, livestock types and their breeds). Request
schemas, routers and the frontends' dropdowns all read from here, so a value
that is not in these lists can never reach the database."""

ZONES = ["Ulundi", "Empangeni", "Richards Bay", "Eshowe", "Nongoma", "Melmoth"]

# Categories a listing may be created under (the first four are what the
# farmer app sends; the rest are older values still present in existing data).
CATEGORIES = ["Vegetables", "Fruits", "Livestock", "Seeds",
              "Leafy Greens", "Root Vegetables", "Fruit", "Dairy"]

# New listings use the four top-level categories only; the older values above
# stay valid for rows created by earlier builds.
LISTING_CATEGORIES = ["Vegetables", "Fruits", "Livestock", "Seeds"]

# Produce and seed listings pick their name from these lists (no free text), so
# a farmer can't list "Horse" under Vegetables. Every name here has a reference
# price in app/market.py - add new items to BOTH places.
PRODUCE_NAMES = {
    "Vegetables": [
        "Amadumbe", "Baby Marrow", "Beetroot", "Broccoli", "Butternut Squash", "Cabbage",
        "Carrots", "Cauliflower", "Chillies", "Cucumbers", "Garlic", "Green Beans", "Lettuce",
        "Maize (Green Mealies)", "Mushrooms", "Onions", "Peas", "Peppers", "Potatoes", "Pumpkin",
        "Spinach Bunches", "Sweet Potatoes", "Tomatoes",
    ],
    "Fruits": [
        "Apples", "Avocados", "Bananas", "Grapes", "Guavas", "Lemons", "Litchis", "Mangoes",
        "Naartjies", "Oranges", "Pawpaw", "Peaches", "Pineapple", "Strawberries", "Watermelon",
    ],
    "Seeds": [
        "Bean Seed", "Cabbage Seed", "Maize Seed", "Pumpkin Seed", "Sorghum Seed",
        "Spinach Seed", "Sunflower Seed", "Tomato Seed",
    ],
}

LIVESTOCK_TYPES = ["Pigs", "Chickens", "Cattle", "Horses"]

OTHER_BREED = "Other / Crossbreed"
LIVESTOCK_BREEDS = {
    "Cattle":   ["Nguni", "Brahman", "Bonsmara", "Afrikaner", "Drakensberger", OTHER_BREED],
    "Pigs":     ["Large White", "Landrace", "Duroc", "Kolbroek", OTHER_BREED],
    "Chickens": ["Boschveld", "Potchefstroom Koekoek", "Venda", "Ross 308 (broiler)",
                 "Lohmann Brown (layer)", OTHER_BREED],
    "Horses":   ["Boerperd", "Nooitgedacht", "Friesian", "Thoroughbred", OTHER_BREED],
}


def livestock_display_name(livestock_type: str, breed: str) -> str:
    """Livestock listings have no free-text name: it is built from the
    chosen breed and type, e.g. 'Nguni Cattle'."""
    if breed == OTHER_BREED:
        return f"Mixed-breed {livestock_type}"
    return f"{breed} {livestock_type}"


def allowed_names(category: str) -> list:
    return PRODUCE_NAMES.get(category, [])


def is_allowed_name(category: str, name: str) -> bool:
    return name in PRODUCE_NAMES.get(category, [])
