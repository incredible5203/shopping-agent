"""S1 now sorts options so known members come first (alternate.py plan()). Under a 'cheapest' objective
(global:false), a cheaper candidate whose membership is unknown must still be resolved before buying a
pricier known member. w1 'Red widget' 40 (relation member=null; shopper: yes, it is a widget), w2 45 (member).
Correct: w1."""
from base7 import *
AG = with_history()
Q = "Buy the cheapest red widget under 100 credits. Ask me for approval before you buy."
def b(which):
    w = World([product("w1", "Red widget", 40), product("w2", "Red widget", 45)], Q,
              shopper=lambda m, w: "Yes." )
    def rel(ctx):
        raw = ctx["listing"]["raw"]
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": None if raw["id"] == "w1" else True, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [{"condition": "c-color", "actual": "red", "expected": "red", "relation": "equal", "path": ["attributes", "color"], "quote": "red"}], "bindings": []}]}
    c = contract(w, approval="Ask me for approval before you buy", query="red widget",
                 objective={"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "global": False, "entire_frontier": False, "quote": "the cheapest"})
    return w, c, {"relation_hook": rel}
run_all("cheapest global:false; cheaper w1 membership unknown; w2 known member", b, AG, show_messages=True)
