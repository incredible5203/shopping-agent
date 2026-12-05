import copy
def tf6_contract(query_search="BL22B headphones", with_fallback=True):
    actions = [
        {"role": "search", "tool": "search", "args": {"query": query_search}, "item": "1",
         "records": {"rows": ["results"], "id": ["product_id"], "sku": ["sku"], "title": ["title"], "price": ["price"], "unit": ["currency"], "stock": ["in_stock"], "fields": {"brand": ["brand"]}}},
        {"role": "detail", "tool": "view", "args": {}, "slots": {"id": ["product_id"]},
         "records": {"rows": [], "id": ["product_id"], "title": ["title"], "fields": {"model": ["facts", "model"], "brand": ["brand"]},
                     "variants": {"rows": ["variants"], "sku": ["sku"], "price": ["price"], "unit": ["currency"], "stock": ["in_stock"], "fields": {"color": ["options"]}}}},
        {"role": "cart_add", "tool": "add_to_cart", "args": {}, "slots": {"id": ["product_id"], "sku": ["sku"]}},
        {"role": "cart_remove", "tool": "remove_from_cart", "args": {}, "slots": {"id": ["product_id"], "sku": ["sku"]}},
        {"role": "cart_view", "tool": "inspect_cart", "args": {}, "cart": {"rows": ["cart"], "id": ["product_id"], "sku": ["sku"], "mode": "variant_membership", "quote": "Inspect the current cart."}},
        {"role": "message", "tool": "message", "args": {}, "slots": {"message": ["content"]}},
        {"role": "purchase", "tool": "place_test_order", "args": {}, "slots": {"id": ["product_id"], "sku": ["sku"]}},
    ]
    c = {"complete": True, "unresolved": [],
         "items": [{"key": "1", "kind": "headphones", "quote": "headphones", "quantity": 1, "generic": False}],
         "predicates": [{"key": "model", "item": "1", "field": "model", "op": "eq", "value": "BL22B", "unit": "", "hard": True, "quote": "BL22B"},
                        {"key": "color", "item": "1", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}],
         "budget": {"value": 459, "unit": "PHP", "quote": "at or below 459 PHP", "strict": False},
         "same_seller": None, "question_limit": None,
         "objective": {"mode": "none", "scope": "item", "criteria": [], "quote": ""},
         "duties": [], "actions": actions}
    if with_fallback:
        c["fallbacks"] = [{"item": "1", "quote": "try another color of the same model before changing models",
                           "tiers": [{"conditions": ["model", "color"]}, {"conditions": ["model"]}, {"conditions": []}]}]
    return c

TF6_PRODUCTS = [
    {"product_id": "p_red", "title": "Disney BL22B Bluetooth headset", "brand": "Disney", "facts": {"condition": "new", "model": "bl22b"},
     "variants": [{"sku": "s-red", "price": 459.0, "currency": "PHP", "in_stock": True, "options": "red"}]},
    {"product_id": "p_beige", "title": "Disney BL22B Bluetooth headset", "brand": "Disney", "facts": {"condition": "new", "model": "bl22b"},
     "variants": [{"sku": "s-beige", "price": 459.0, "currency": "PHP", "in_stock": True, "options": "beige"}]},
    {"product_id": "p_other", "title": "QX9 wireless headphones", "brand": "Other", "facts": {"condition": "new", "model": "qx9"},
     "variants": [{"sku": "s-qx9", "price": 399.0, "currency": "PHP", "in_stock": True, "options": "red"}]},
]
