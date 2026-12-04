"""NOT / ne value-question polarity. 'Buy one widget under 100 credits, anything but red.'
w1 crimson (40, cheaper), w2 navy (45). Correct purchase: w2. Relation model abstains on colour values.
Two coherent shoppers (crimson counts as red for both):
  intent  - answers whether the item meets what the shopper actually wants ('anything but red')
  literal - answers whether the observed colour counts as red
Four extractions of the same sentence: NOT(atom eq red) with atom quote 'red' / 'anything but red';
flat 'ne red' with quote 'anything but red' / 'red'."""
from base7 import *
AG = with_history()
QN = "Buy one widget under 100 credits, anything but red. Ask me for approval before you buy."
SHOPPERS = {
    "intent": lambda m, w: ("No, crimson is a shade of red and I don't want red." if "crimson" in m.casefold() and not m.startswith("May I buy")
                            else "Yes, navy is fine." if "navy" in m.casefold() and not m.startswith("May I buy") else "Yes."),
    "literal": lambda m, w: ("Yes, crimson counts as red." if "crimson" in m.casefold() and not m.startswith("May I buy")
                             else "No, navy is not red." if "navy" in m.casefold() and not m.startswith("May I buy") else "Yes."),
}
def reply(ctx):
    t = ctx["reply"]
    ans = True if re.match(r"\s*yes\b", t, re.I) else False if re.match(r"\s*no\b", t, re.I) else None
    out = {"answers": [{"id": ctx["question"]["id"], "answer": ans, "quote": t}] if ans is not None else [], "changes": [], "conditions": [], "no_preference": False}
    if ctx.get("verify_conditions"):
        out["conditions_accounted"] = True
    return out
def rel(ctx):
    raw = ctx["listing"]["raw"]
    return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True, "preserved_qualifiers": True, "contradictions": [],
                           "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
SHAPES = {
    "NOT(eq red) atom quote 'red'": ("eq", "red", True),
    "NOT(eq red) atom quote 'anything but red'": ("eq", "anything but red", True),
    "flat ne red, quote 'anything but red'": ("ne", "anything but red", False),
    "flat ne red, quote 'red'": ("ne", "red", False),
}
for shape, (op, quote, tree) in SHAPES.items():
    for sname, shopper in SHOPPERS.items():
        def b(which, op=op, quote=quote, tree=tree, shopper=shopper):
            w = World([product("w1", "Crimson widget", 40, color="crimson"), product("w2", "Navy widget", 45, color="navy")], QN, shopper=shopper)
            c = contract(w, kind="widget", quote="widget", query="widget", approval="Ask me for approval before you buy",
                         constraints=[{"id": "c-red", "field": "color", "op": op, "value": "red", "unit": "", "hard": True, "quote": quote, "exact": False}])
            if tree:
                c["items"][0]["requirement"] = {"not": {"atom": "c-red"}}
            return w, c, {"relation_hook": rel, "reply_hook": reply}
        r = run_all(f"{shape} / shopper={sname}", b, AG)
        for k, v in r.items():
            if k in ("S0", "S1"):
                print(f"      {k}: msgs={v['messages'][:2]}")
