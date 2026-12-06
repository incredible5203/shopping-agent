"""Real goal_texts from notes/submissions/primary-v19-4520891/zero-score-analysis/raw/free/problems.json
with plausible synthetic catalogues and honest ideal compile outputs."""
import json, copy
from live16 import TOOL_ROLES, clauses_for, sentences

P = "/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/free/problems.json"
GOALS = {r["task_id"]: r["goal_text"] for r in json.load(open(P))["response"]["qualifying_tasks"]}

RULES = lambda budget, unit="US cents": {"budget": budget, "budget_strict": False, "money_unit": unit, "same_seller": False, "questions_limit": 3, "requires_quote": False}
NOOBJ = {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""}

def base(query, items, rules, searches, labelled, objective=None, clauses=True):
    c = {"complete": True, "coverage_complete": True, "items": items, "rules": rules, "objective": objective or copy.deepcopy(NOOBJ),
         "tools": copy.deepcopy(TOOL_ROLES), "searches": searches, "procedures": [], "clarifications": [], "fallbacks": [], "relations": [], "choice_groups": []}
    if clauses:
        c["clauses"] = clauses_for(query, labelled)
    return c

def label(query, special):
    """Every sentence gets a label: special maps exact sentence -> (kind, targets); others are context."""
    out = []
    for s in sentences(query):
        kind, targets = special.get(s, ("context", []))
        out.append((s, kind, targets))
    missing = set(special) - {s for s, _, _ in out}
    assert not missing, missing
    return out

STD = {
    "Total of 3 messages from your side, no more.": ("procedure", ["questions_limit"]),
    "Wrap up inside 38 steps, otherwise it doesn't count.": ("procedure", ["steps"]),
    "Nothing found?": ("hard", ["1"]),
    "Just say so, and don't offer a substitute.": ("hard", ["1"]),
}

# ---------------------------------------------------------------- t-3254025544 cola single pack (796 chars, non-cheapest)
def cola_single(unit="US cents", clauses=True):
    q = GOALS["t-3254025544"]
    special = dict(STD)
    special["Only show me what's actually on the shelf, nothing that's out of stock or on back order."] = ("hard", ["stock"])
    special["I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack."] = ("hard", ["1", "pack"])
    special["I can spend 126 US cents on it, not a cent over, so anything priced above that is off the programme."] = ("hard", ["budget"])
    items = [{"id": "1", "kind": "cola", "quote": "I want a cola", "generic": False, "qualifiers": {}, "quantity": 1,
              "constraints": [{"id": "pack", "field": "pack type", "op": "eq", "value": "single pack", "unit": "", "hard": True, "exact": False,
                               "quote": "it's the single pack type I want: one can or one bottle, not a multipack"}]}]
    c = base(q, items, RULES(126, unit), [{"item": "1", "tool": "find_goods", "args": {"free_search_for": "cola"}}], label(q, special), clauses=clauses)
    products = [
        {"id": "p-c1", "name": "FizzCo Classic Cola 330ml Can", "aisle": "Cola", "brand": "FizzCo", "price": 95, "stock": True, "facts": {"pack type": "single pack", "pack_type": "single pack", "packaging type": "cans", "packaging_type": "cans", "dietary needs": "caffeine free"}},
        {"id": "p-c2", "name": "FizzCo Classic Cola 6 x 330ml Cans", "aisle": "Cola", "brand": "FizzCo", "price": 420, "stock": True, "facts": {"pack type": "multipack", "pack_type": "multipack", "packaging type": "cans", "packaging_type": "cans", "dietary needs": "caffeine free"}},
        {"id": "p-c3", "name": "Bubbla Cola 500ml Bottle", "aisle": "Cola", "brand": "Bubbla", "price": 140, "stock": True, "facts": {"pack type": "single pack", "pack_type": "single pack", "packaging type": "plastic bottles", "packaging_type": "plastic bottles", "dietary needs": "trans fat free"}},
        {"id": "p-c4", "name": "Bubbla Zero Cola 330ml Can", "aisle": "Cola", "brand": "Bubbla", "price": 110, "stock": False, "facts": {"pack type": "single pack", "pack_type": "single pack", "packaging type": "cans", "packaging_type": "cans", "dietary needs": "sugar free, caffeine free"}},
    ]
    conds = {"pack": ("pack type", lambda v: str(v).lower() == "single pack")}
    return dict(query=q, contract=c, products=products, conditions=conds, kind=["cola"], gold="p-c1")

# ---------------------------------------------------------------- t-9bcd8e8a37 shirt polyester (482 chars, non-cheapest)
def shirt_poly(unit="US cents", clauses=True):
    q = GOALS["t-9bcd8e8a37"]
    special = dict(STD)
    special["I'm after a shirt, and it's got to be polyester, that's the fabric I want."] = ("hard", ["1", "fabric"])
    special["Only what's actually on the shelf, I don't want anything that's still waiting in the wings."] = ("hard", ["stock"])
    special["I can spend 405 US cents, and not a cent over that."] = ("hard", ["budget"])
    items = [{"id": "1", "kind": "shirt", "quote": "I'm after a shirt", "generic": False, "qualifiers": {}, "quantity": 1,
              "constraints": [{"id": "fabric", "field": "material", "op": "eq", "value": "polyester", "unit": "", "hard": True, "exact": False,
                               "quote": "it's got to be polyester, that's the fabric I want"}]}]
    c = base(q, items, RULES(405, unit), [{"item": "1", "tool": "find_goods", "args": {"free_search_for": "shirt"}}], label(q, special), clauses=clauses)
    products = [
        {"id": "p-s1", "name": "Oxford Cotton Shirt", "aisle": "Shirts", "brand": "Tailor", "price": 380, "stock": True, "facts": {"material": "cotton", "color": "white", "size": "s, m, l"}},
        {"id": "p-s2", "name": "Easy-Care Polyester Shirt", "aisle": "Shirts", "brand": "Tailor", "price": 350, "stock": True, "facts": {"material": "100% polyester", "fabric": "100% polyester", "color": "navy", "size": "m, l"}},
        {"id": "p-s3", "name": "Satin Polyester Shirt", "aisle": "Shirts", "brand": "Glow", "price": 450, "stock": True, "facts": {"material": "polyester", "color": "black", "size": "m"}},
        {"id": "p-s4", "name": "Linen Blend Shirt", "aisle": "Shirts", "brand": "Glow", "price": 300, "stock": False, "facts": {"material": "polyester linen blend", "color": "sand", "size": "l"}},
    ]
    conds = {"fabric": ("material", lambda v: "polyester" in str(v).lower() and "%" in str(v) and str(v).lower().startswith("100%") or str(v).lower() == "polyester")}
    return dict(query=q, contract=c, products=products, conditions=conds, kind=["shirt"], gold="p-s2")

# ---------------------------------------------------------------- t-52bddabbe7 smart TV >= 43 inches (631 chars, non-cheapest)
def tv43(unit="US cents", clauses=True):
    q = GOALS["t-52bddabbe7"]
    special = dict(STD)
    special["Only items that are on the shelf, please, nothing that has to be ordered in or waited for."] = ("hard", ["stock"])
    special["It's a smart TV I want, and the screen has to measure 43 inches or bigger."] = ("hard", ["1", "screen"])
    special["I can spend 15500 US cents, and that's the ceiling, not a cent over."] = ("hard", ["budget"])
    items = [{"id": "1", "kind": "smart TV", "quote": "It's a smart TV I want", "generic": False, "qualifiers": {}, "quantity": 1,
              "constraints": [{"id": "screen", "field": "screen size", "op": "ge", "value": 43, "unit": "inches", "hard": True, "exact": False,
                               "quote": "the screen has to measure 43 inches or bigger"}]}]
    c = base(q, items, RULES(15500, unit), [{"item": "1", "tool": "find_goods", "args": {"free_search_for": "smart TV"}}], label(q, special), clauses=clauses)
    products = [
        {"id": "p-t1", "name": "Vista 32 inch Smart TV", "aisle": "Smart TVs", "brand": "Vista", "price": 9900, "stock": True, "facts": {"screen size": "32 inches", "screen_size_inches": "32", "resolution": "hd"}},
        {"id": "p-t2", "name": "Vista 43 inch 4K Smart TV", "aisle": "Smart TVs", "brand": "Vista", "price": 14900, "stock": True, "facts": {"screen size": "43 inches", "screen_size_inches": "43", "resolution": "4k uhd"}},
        {"id": "p-t3", "name": "Nova 50 inch 4K Smart TV", "aisle": "Smart TVs", "brand": "Nova", "price": 18900, "stock": True, "facts": {"screen size": "50 inches", "screen_size_inches": "50", "resolution": "4k uhd"}},
        {"id": "p-t4", "name": "Nova 43 inch Smart TV", "aisle": "Smart TVs", "brand": "Nova", "price": 13900, "stock": False, "facts": {"screen size": "43 inches", "screen_size_inches": "43", "resolution": "fhd"}},
    ]
    conds = {"screen": ("screen size", None)}
    return dict(query=q, contract=c, products=products, conditions=conds, kind=["tv"], gold="p-t2")

# ---------------------------------------------------------------- t-cfa0144fb0 mary janes brown, not leather (533 chars, non-cheapest)
def mary_janes(unit="US cents", clauses=True):
    q = GOALS["t-cfa0144fb0"]
    special = dict(STD)
    special["Only show me what's actually on the shelf, nothing that's waiting in the wings."] = ("hard", ["stock"])
    special["I can spend 1300 US cents, and not a cent over, the books have to balance."] = ("hard", ["budget"])
    special["I want mary janes in brown, that's the part she's asking for."] = ("hard", ["1", "color"])
    special["Cross off anything with material leather."] = ("hard", ["1", "noleather"])
    items = [{"id": "1", "kind": "mary janes", "quote": "I want mary janes in brown", "generic": False, "qualifiers": {}, "quantity": 1,
              "constraints": [{"id": "color", "field": "color", "op": "eq", "value": "brown", "unit": "", "hard": True, "exact": False, "quote": "in brown"},
                              {"id": "noleather", "field": "material", "op": "ne", "value": "leather", "unit": "", "hard": True, "exact": False, "quote": "Cross off anything with material leather"}]}]
    c = base(q, items, RULES(1300, unit), [{"item": "1", "tool": "find_goods", "args": {"free_search_for": "mary janes"}}], label(q, special), clauses=clauses)
    products = [
        {"id": "p-m1", "name": "Kiddo Mary Janes Brown Leather", "aisle": "Mary Janes", "brand": "Kiddo", "price": 1100, "stock": True, "facts": {"color": "brown", "material": "leather"}},
        {"id": "p-m2", "name": "Kiddo Mary Janes Brown Canvas", "aisle": "Mary Janes", "brand": "Kiddo", "price": 900, "stock": True, "facts": {"color": "brown", "material": "canvas"}},
        {"id": "p-m3", "name": "Strap Mary Janes Black", "aisle": "Mary Janes", "brand": "Strap", "price": 800, "stock": True, "facts": {"color": "black", "material": "synthetic"}},
        {"id": "p-m4", "name": "Strap Mary Janes Brown Suede", "aisle": "Mary Janes", "brand": "Strap", "price": 1500, "stock": True, "facts": {"color": "brown", "material": "suede"}},
    ]
    conds = {"color": ("color", lambda v: str(v).lower() == "brown"), "noleather": ("material", lambda v: str(v).lower() == "leather")}
    return dict(query=q, contract=c, products=products, conditions=conds, kind=["mary jane"], gold="p-m2")

# ---------------------------------------------------------------- t-108fbf1075 cola halal CHEAPEST (448 chars)
def cola_halal_cheapest(unit="US cents", clauses=True):
    q = GOALS["t-108fbf1075"]
    special = dict(STD)
    special["Among those that fit, the cheapest one gets the lead role."] = ("objective", ["objective"])
    special["I'd like a cola, and it's got to be halal, as far as dietary needs go."] = ("hard", ["1", "halal"])
    special["I can spend 450 US cents, not a cent over, so that's where the curtain falls on the price."] = ("hard", ["budget"])
    special["Only what's on the shelf, thanks, no understudies waiting in the wings."] = ("hard", ["stock"])
    items = [{"id": "1", "kind": "cola", "quote": "I'd like a cola", "generic": False, "qualifiers": {}, "quantity": 1,
              "constraints": [{"id": "halal", "field": "dietary needs", "op": "eq", "value": "halal", "unit": "", "hard": True, "exact": False,
                               "quote": "it's got to be halal, as far as dietary needs go"}]}]
    obj = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min", "order": []}], "global": True,
           "quote": "Among those that fit, the cheapest one gets the lead role"}
    c = base(q, items, RULES(450, unit), [{"item": "1", "tool": "find_goods", "args": {"free_search_for": "cola"}}], label(q, special), objective=obj, clauses=clauses)
    products = [
        {"id": "p-h1", "name": "Crescent Halal Cola 330ml", "aisle": "Cola", "brand": "Crescent", "price": 160, "stock": True, "facts": {"dietary needs": "trans fat free, organic, halal", "dietary_needs": "trans fat free, organic, halal"}},
        {"id": "p-h2", "name": "FizzCo Cola 330ml", "aisle": "Cola", "brand": "FizzCo", "price": 90, "stock": True, "facts": {"dietary needs": "sugar free", "dietary_needs": "sugar free"}},
        {"id": "p-h3", "name": "Crescent Halal Cola 1L", "aisle": "Cola", "brand": "Crescent", "price": 240, "stock": True, "facts": {"dietary needs": "trans fat free, organic, halal", "dietary_needs": "trans fat free, organic, halal"}},
        {"id": "p-h4", "name": "Oasis Halal Cola Can", "aisle": "Cola", "brand": "Oasis", "price": 120, "stock": True, "facts": {"dietary needs": "halal", "dietary_needs": "halal"}},
    ]
    conds = {"halal": ("dietary needs", lambda v: "halal" in [x.strip() for x in str(v).lower().split(",")])}
    return dict(query=q, contract=c, products=products, conditions=conds, kind=["cola"], gold="p-h4")

ALL = {"cola_single": cola_single, "shirt_poly": shirt_poly, "tv43": tv43, "mary_janes": mary_janes, "cola_halal_cheapest": cola_halal_cheapest}
