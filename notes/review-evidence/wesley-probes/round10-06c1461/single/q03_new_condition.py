"""Hidden need revealed by the shopper becomes a NEW condition. Is it interpreted against already-opened listings?
Suite-160-shaped request (US cents, text stock, 3 messages, approval, Nothing-found sentence)."""
from base7 import *
import e2e_src as E   # review5 e2e definitions (world/catalog/compiled/observe/relation/shopper); its own module-level agent is unused

def relation_norm(ctx):
    """ideal relation model: equal iff the values mean the same (ignores case, spaces and hyphens)."""
    raw = ctx["listing"]["raw"]; rels = []
    norm = lambda s: re.sub(r"[\s\-]", "", s.casefold())
    for item in ctx["items"]:
        vals = []
        for c in item.get("constraints", []):
            a = raw.get("attributes", {}).get(c["field"])
            if isinstance(a, str) and isinstance(c.get("value"), str) and not c.get("exact"):
                vals.append({"condition": c["id"], "actual": a, "expected": c["value"], "relation": "equal" if norm(a) == norm(c["value"]) else "different", "path": ["attributes", c["field"]], "quote": a})
        rels.append({"item": item["id"], "id": ctx["listing"]["id"], "sku": ctx["listing"]["sku"], "member": "router" in raw["title"].casefold(), "preserved_qualifiers": True,
                     "contradictions": [], "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": vals, "bindings": []})
    return {"relations": rels}

def task(label, *, cheapest=False, global_scope=True, said="Wi-Fi 6", max_steps=38, products=None):
    def b(which):
        q = (E.CHEAP if cheapest else "") + E.BASE
        prods = products or E.catalog()
        def shopper(m, w):
            if "requirement for the observed property" in m or m.startswith("What "):
                return f"Yes, it really has to be {said}. The old one kept dropping out." if re.search(r"wifi[ _]standard", m) else "No, I'm not fussy about that."
            if m.startswith("Does ") or "meet your requirement" in m:
                return "Yes." if "Wi-Fi 6" in m and "Wi-Fi 5" not in m else "No."
            if m.startswith("May I buy"):
                return "Yes, go ahead and place it."
            return "I'm not sure what you mean."
        def reply(ctx):
            text, q = ctx["reply"], ctx["question"]
            if q.get("propositions") == ["observed_property"]:
                if text.startswith("Yes, it really has to be"):
                    return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": said, "unit": "", "hard": True, "quote": f"it really has to be {said}"}], "conditions": [], "no_preference": False}
                return {"answers": [], "changes": [], "conditions": [], "no_preference": True}
            ans = True if text.startswith("Yes") else False if text.startswith("No") else None
            return {"answers": [{"id": q["id"], "answer": ans, "quote": text}] if ans is not None else [], "changes": [], "conditions": [], "no_preference": False}
        w = World(prods, q, max_steps=max_steps, shopper=shopper)
        return w, E.compiled(q, cheapest=cheapest, global_scope=global_scope), {"observe_hook": E.observe, "relation_hook": relation_norm, "reply_hook": reply}
    both(label, b, show_messages=True)

task("A. plain, shopper says 'Wi-Fi 6' (listing spelling)")
task("A'. plain, shopper says 'WiFi 6' (paraphrase of listing 'Wi-Fi 6')", said="WiFi 6")
task("D. cheapest (global=false), shopper says 'Wi-Fi 6'", cheapest=True, global_scope=False)
task("D'. cheapest (global=false), shopper says 'WiFi 6'", cheapest=True, global_scope=False, said="WiFi 6")
