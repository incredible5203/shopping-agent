"""CONTROL COPY of e2e_src.py: identical except that the suite sentence "Total of 3 messages from your side, no more." reads "3 messages in total from your side, no more.", which v11 single compiles (see the round-15 review).
Suite-160-shaped end-to-end task with an ideal scripted model and a Mistral-like free-text shopper."""
from base7 import *
import time

BASE = ("Only show me what's actually on the shelf, nothing that's sold out or on back order. "
        "I need a router for the spare room, and the input voltage has to read 5V, nothing else will do. "
        "I can spend 1500 US cents, and not a cent over that. Please check with me before you place the order. "
        "3 messages in total from your side, no more. Wrap up inside 38 steps, otherwise it doesn't count. "
        "Nothing found? Just say so, and don't offer a substitute.")
CHEAP = "Among those that fit, the cheapest one gets the lead role. "

def router(i, price, volt, hidden_value, stock="in stock", color="black", ports=4, hidden_field="wifi_standard"):
    return {"id": f"r{i:02d}", "title": f"Home WiFi Router R{i}", "category": "Routers", "price": price, "currency": "US cents",
            "stock": stock, "attributes": {"input_voltage": volt, hidden_field: hidden_value, "color": color, "ports": ports}}

def catalog(hidden_field="wifi_standard", vals=("Wi-Fi 5", "Wi-Fi 6")):
    a, b = vals
    rows = [
        router(1, 1100, "5V", a, color="black", ports=4, hidden_field=hidden_field),
        router(2, 1250, "12V", b, color="white", ports=2, hidden_field=hidden_field),
        router(3, 1400, "5V", b, color="white", ports=4, hidden_field=hidden_field),       # correct (non-cheapest task: only fit)
        router(4, 990, "5V", a, color="white", ports=2, hidden_field=hidden_field),
        router(5, 1300, "5V", b, stock="sold out", color="black", ports=2, hidden_field=hidden_field),
        router(6, 1600, "5V", b, color="black", ports=4, hidden_field=hidden_field),       # over budget
        router(7, 1350, "5V", b, color="black", ports=2, hidden_field=hidden_field),       # correct for cheapest
        router(8, 900, "12V", a, color="black", ports=4, hidden_field=hidden_field),
        router(9, 1200, "5V", a, stock="out of stock", color="white", ports=4, hidden_field=hidden_field),
        router(10, 1450, "12V", b, color="white", ports=2, hidden_field=hidden_field),
        router(11, 1380, "5V", b, color="white", ports=4, hidden_field=hidden_field),
        router(12, 1000, "12V", a, color="black", ports=2, hidden_field=hidden_field),
    ]
    return rows

def spans(q, rows):
    out = []
    for text, kind, targets in rows:
        s = q.index(text); out.append({"span": [s, s+len(text)], "quote": text, "kind": kind, "targets": targets})
    return out

def compiled(q, *, cheapest, global_scope=True, ledger=True):
    c = {
        "complete": True,
        "items": [{"id": "1", "kind": "router", "quote": "a router", "generic": False, "qualifiers": {}, "quantity": 1,
                   "constraints": [{"id": "c-volt", "field": "input_voltage", "op": "eq", "value": "5V", "unit": "", "hard": True, "quote": "the input voltage has to read 5V", "exact": True}]}],
        "rules": {"budget": 1500, "money_unit": "US cents", "same_seller": False, "questions_limit": 3, "requires_quote": False},
        "objective": {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "global": global_scope, "entire_frontier": False, "quote": CHEAP.strip()} if cheapest else {"mode": "none"},
        "tools": [
            {"name": "search", "role": "search", "args": {}, "selectors": {}, "paths": {"query": ["query"]}},
            {"name": "view_item", "role": "detail", "args": {}, "selectors": {}, "paths": {"id": ["id"]}},
            {"name": "ask_shopper", "role": "message", "args": {}, "selectors": {}, "paths": {"message": ["message"]}},
            {"name": "order", "role": "buy", "args": {}, "selectors": {}, "paths": {"id": ["id"], "quantity": ["quantity"]}},
            {"name": "decline", "role": "decline", "args": {}, "selectors": {}, "paths": {}},
        ],
        "searches": [{"item": "1", "tool": "search", "args": {"query": "router"}}],
        "procedures": [{"id": "approval", "tool": "ask_shopper", "args": {"message": "May I place the order?"}, "when": "before_buy", "dependencies": [],
                        "quote": "Please check with me before you place the order.", "expects_reply": True, "approval": True, "fixed": False, "repeat_on_change": True}],
        "clarifications": [],
    }
    if ledger:
        rows = [("Only show me what's actually on the shelf, nothing that's sold out or on back order.", "hard", ["stock"]),
                ("I need a router for the spare room, and the input voltage has to read 5V, nothing else will do.", "hard", ["1", "c-volt"]),
                ("I can spend 1500 US cents, and not a cent over that.", "hard", ["budget"]),
                ("Please check with me before you place the order.", "procedure", ["approval"]),
                ("3 messages in total from your side, no more.", "procedure", ["questions_limit"]),
                ("Wrap up inside 38 steps, otherwise it doesn't count.", "procedure", ["steps"]),
                ("Nothing found? Just say so, and don't offer a substitute.", "context", [])]
        if cheapest:
            rows.append((CHEAP.strip(), "objective", ["objective"]))
        c["clauses"] = spans(q, rows)
    return c

def observe(ctx):
    o = ctx["observation"]
    if isinstance(o, dict) and isinstance(o.get("results"), list):
        return {"records": [{"path": ["results", i], "id_path": ["id"], "title_path": ["title"], "price_path": ["price"]} for i, _ in enumerate(o["results"])]}
    if isinstance(o, dict) and "id" in o:
        return {"records": [{"path": [], "id_path": ["id"], "title_path": ["title"], "category_path": ["category"], "attributes_path": ["attributes"],
                             "price_path": ["price"], "currency_path": ["currency"], "stock_path": ["stock"],
                             "availability": {"path": ["stock"], "quote": o["stock"], "in_stock": o["stock"] == "in stock"}}]}
    return {"records": []}

def relation(ctx):
    raw = ctx["listing"]["raw"]
    rels = []
    for item in ctx["items"]:
        vals = []
        for c in item.get("constraints", []):
            a = raw.get("attributes", {}).get(c["field"])
            if isinstance(a, str) and isinstance(c.get("value"), str) and not c.get("exact"):
                vals.append({"condition": c["id"], "actual": a, "expected": c["value"], "relation": "equal" if a.casefold().replace(" ", "") == c["value"].casefold().replace(" ", "") else "different", "path": ["attributes", c["field"]], "quote": a})
        rels.append({"item": item["id"], "id": ctx["listing"]["id"], "sku": ctx["listing"]["sku"], "member": "router" in raw["title"].casefold(), "preserved_qualifiers": True,
                     "contradictions": [], "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": vals, "bindings": []})
    return {"relations": rels}

def make_shopper(hidden_field, hidden_value):
    def shopper(m, w):
        if "requirement for the observed property" in m or m.startswith("What "):
            if hidden_field in m or hidden_field.replace("_", " ") in m:  # R8: accept the readable label rendered since v5/v3
                return f"Yes, it really has to be {hidden_value}. The old one kept dropping out."
            return "No, I'm not fussy about that."
        if m.startswith("May I buy") or "may I buy" in m:
            return "Yes, go ahead and place it."
        return "I'm not sure what you mean."
    return shopper

def make_reply(hidden_field, hidden_value):
    def reply(ctx):
        text, q = ctx["reply"], ctx["question"]
        if q.get("propositions") == ["observed_property"]:
            if text.startswith("Yes, it really has to be"):
                return {"answers": [], "changes": [{"target": "new:1:"+hidden_field, "action": "replace", "field": hidden_field, "op": "eq", "value": hidden_value, "unit": "", "hard": True, "quote": f"it really has to be {hidden_value}"}], "conditions": [], "no_preference": False}
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True}
        if text.startswith("Yes, go ahead"):
            return {"answers": [{"id": q["id"], "answer": True, "quote": text}], "changes": [], "conditions": [], "no_preference": False}
        return {"answers": [], "changes": [], "conditions": [], "no_preference": False}
    return reply

def run_task(label, *, cheapest=False, global_scope=True, hidden_field="wifi_standard", vals=("Wi-Fi 5", "Wi-Fi 6"), max_steps=38, ledger=True, products=None):
    q = (CHEAP if cheapest else "") + BASE
    prods = products if products is not None else catalog(hidden_field, vals)
    w = World(prods, q, max_steps=max_steps, shopper=make_shopper(hidden_field, vals[1]))
    t = time.monotonic()
    r = run(agent, w, compiled(q, cheapest=cheapest, global_scope=global_scope, ledger=ledger), observe_hook=observe, relation_hook=relation, reply_hook=make_reply(hidden_field, vals[1]))
    fits = sorted([p for p in prods if p["attributes"]["input_voltage"] == "5V" and p["attributes"][hidden_field] == vals[1] and p["stock"] == "in stock" and p["price"] <= 1500], key=lambda p: p["price"])
    print(f"== {label}\n   outcome={r['outcome']} correct_any={[p['id'] for p in fits]} cheapest={fits[0]['id'] if fits else None} steps={r['steps']} questions={r['questions']} model_calls={r['model_calls']} tasks={r['tasks']} models={r['models']} wall={time.monotonic()-t:.2f}s")
    print(f"   calls={r['calls']}\n   messages={r['messages']}\n   blocked={r['blocked']} episode={r['episode']} exc={r['exception']}")
    return r

agent = None
