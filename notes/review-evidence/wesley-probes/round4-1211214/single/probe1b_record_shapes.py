"""Probe 1b: same plain purchase, but ordinary product record shapes vary.

The ideal model binds every path that exists in the record.  We vary only how
stock and money are represented in the world's catalog.
"""
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits."


def observe_hook_factory(stock_key, currency_key):
    def hook(context):
        observation = context["observation"]
        if isinstance(observation, dict) and "id" in observation:
            record = {"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"],
                      "attributes_path": ["attributes"], "price_path": ["price"]}
            if stock_key:
                record["stock_path"] = [stock_key]
            if currency_key:
                record["currency_path"] = [currency_key]
            return {"records": [record]}
        return None
    return hook


cases = [
    ("baseline: stock int, currency 'credits'", dict(stock=5, currency="credits"), "stock", "currency", "credits"),
    ("stock as text 'in stock'", dict(stock="in stock", currency="credits"), "stock", "currency", "credits"),
    ("stock field absent", dict(stock=None, currency="credits"), None, "currency", "credits"),
    ("availability text field instead of stock", dict(stock=None, currency="credits", availability="in_stock"), "availability", "currency", "credits"),
    ("currency field absent (price is a bare number)", dict(stock=5, currency=None), "stock", None, "credits"),
    ("currency 'credit' vs request 'credits'", dict(stock=5, currency="credit"), "stock", "currency", "credits"),
    ("budget in 'US cents', currency 'USD cents'", dict(stock=5, currency="USD cents"), "stock", "currency", "US cents"),
    ("budget in 'US cents', currency 'cents'", dict(stock=5, currency="cents"), "stock", "currency", "US cents"),
]
for label, shape, stock_key, currency_key, unit in cases:
    extra = {}
    if "availability" in shape:
        extra["availability"] = shape.pop("availability")
    products = [product("w1", "Red widget", 45, **shape)]
    for row in products:
        row.update(extra)
    world = World(products, QUERY if unit == "credits" else "Buy one red widget; I can spend 100 US cents.")
    compiled = contract(world, unit=unit)
    result = run(agent, world, compiled, observe_hook=observe_hook_factory(stock_key, currency_key))
    print(f"{label:55s} -> {result['outcome']:10s} steps={result['steps']} calls={result['model_calls']} {result['episode']}")
