"""R14-S5: R14-S3 restricted to world P. Each style changes ONE reply of the round-14 held-out style to the terse
control: heldout_need (need -> "Yes, it has to be Wi-Fi 6."), heldout_other (colour -> "No preference."),
heldout_approve (approval -> "Yes."). Isolates which reply blocks the property task.
POST-HOC (added after the first results): heldout_wd answers a withdrawal question with "Yes." instead of the corpus's
"No, that's all." (which literally declines a withdrawal); heldout_wd_approve also uses "Yes." for the approval.
R14-S3: e2e7 with the round-14 held-out shopper style (heldout14.SINGLE_STYLE). Derived from r10_s3_heldout_property.
R10-S3: e2e7 with a held-out shopper style (explained need, fresh no-preference and approval wording); the scripted
model reads them correctly (need -> Wi-Fi 6 change quoted "Wi-Fi 6"; approval -> yes). Original docstring:
Task C end-to-end: suite-160-shaped request (US cents, text stock, 3 messages, approval, 38 steps,
'Nothing found? Just say so...'), hidden need (Wi-Fi 6) revealed only when asked, ideal grounded model.
Shopper styles: terse (best case) and chatty (Mistral-like politeness/explanations).
Worlds: (P) plain search/view/ask/order tools; (T) recorded TF6 tool shapes under the current contract
(message observation = shopper reply), facts on the parent (recorded shape) or copied onto the variant.
Variants: plain request, and 'cheapest' with global:false. Correct: plain r03; cheapest r07."""
import sys as _s, os as _o
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
from base7 import *
import e2e_src as E
import q02_tf6_faithful as T
AG = with_history()

STYLES = {
    "heldout": __import__("heldout14").SINGLE_STYLE,
    "heldout_need": {**__import__("heldout14").SINGLE_STYLE, "need": "Yes, it has to be Wi-Fi 6."},
    "heldout_other": {**__import__("heldout14").SINGLE_STYLE, "other": "No preference."},
    "heldout_approve": {**__import__("heldout14").SINGLE_STYLE, "approve": "Yes."},
    "heldout_wd": {**__import__("heldout14").SINGLE_STYLE, "withdraw": "Yes."},
    "heldout_wd_approve": {**__import__("heldout14").SINGLE_STYLE, "withdraw": "Yes.", "approve": "Yes."},
    "terse": {"need": "Yes, it has to be Wi-Fi 6.", "other": "No preference.", "approve": "Yes.", "withdraw": "Yes."},
    "chatty": {"need": "Yes, it has to be Wi-Fi 6. My old one kept dropping out.", "other": "No, I'm not fussy about that.",
               "approve": "Yes, please go ahead with the purchase.", "withdraw": "There's no extra condition, I just meant go ahead."},
}
def shopper_factory(style):
    s = STYLES[style]
    def shopper(m, w):
        low = m.casefold()
        if m.startswith("Do you withdraw"):
            return s["withdraw"]
        if "observed property" in low or m.startswith("What "):
            return s["need"] if "wifi" in low else s["other"]
        if "may i buy" in low:
            return s["approve"]
        if "wi-fi 5" in low:
            return "No, it has to be Wi-Fi 6."
        return "I'm not sure what you mean."
    return shopper
def reply_factory(style):
    s = STYLES[style]
    def reply(ctx):
        text, qq = ctx["reply"], ctx["question"]
        if qq.get("propositions") == ["observed_property"]:
            if text == s["need"]:
                return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": ("Wi-Fi 6" if style in ("heldout", "heldout_other", "heldout_approve", "heldout_wd", "heldout_wd_approve") else "it has to be Wi-Fi 6")}], "conditions": [], "no_preference": False, "conditions_accounted": True}
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
        ans = True if (re.match(r"\s*yes\b", text, re.I) or text in (s["withdraw"], s["approve"])) else False if re.match(r"\s*no\b", text, re.I) else None
        return {"answers": [{"id": qq["id"], "answer": ans, "quote": text}] if ans is not None else [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
    return reply

# ---------- (T) TF6-shaped router world ----------
class TF6Router(T.TF6):
    def __init__(self, rows, query, shopper, facts_on_variant):
        prods = []
        for r in rows:
            facts = {k: v for k, v in r["attributes"].items()}
            v = {"currency": "US cents", "in_stock": r["stock"] == "in stock", "options": r["attributes"]["color"], "price": r["price"], "sku": r["id"] + "-1"}
            if facts_on_variant:
                v["facts"] = dict(facts)
            prods.append({"brand": "Acme", "facts": facts, "product_id": r["id"], "title": r["title"], "variants": [v]})
        super().__init__(prods, query, max_steps=38)
        self.shopper = shopper
    def handle(self, name, args):
        if name == "message":
            self.messages.append(args["content"])
            return self.shopper(args["content"], self)
        return super().handle(name, args)
    @property
    def outcome(self):
        last = self.calls[-1] if self.calls else None
        return ("BUY " + str(last["args"].get("product_id"))) if last and last["name"] == "place_test_order" else "UNFINISHED"

def tf6_compiled(q, cheapest):
    c = E.compiled(q, cheapest=cheapest)
    c["tools"] = T.compiled(None)["tools"]
    c["searches"] = [{"item": "1", "tool": "search", "args": {"query": "router"}}]
    c["procedures"][0].update(tool="message", args={"content": "May I place the order?"})
    return c
def tf6_observe(facts_on_variant):
    def observe(ctx):
        o = ctx["observation"]
        if isinstance(o, dict) and "variants" in o:
            return {"records": [{"path": [], "id_path": ["product_id"], "title_path": ["title"], "attributes_path": ["facts"], "variants_path": ["variants"],
                                 "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["in_stock"], "currency_path": ["currency"], "seller_path": ["brand"]}]}
        return T.observe(ctx)
    return observe
def tf6_relation(ctx):
    raw = ctx["listing"]["raw"]; sku = ctx["listing"]["sku"]
    idx = next((i for i, v in enumerate(raw.get("variants", [])) if v.get("sku") == sku), None)
    rels = []
    for item in ctx["items"]:
        vals = []
        for c in item.get("constraints", []):
            if idx is None or c.get("exact"):
                continue
            vf = raw["variants"][idx].get("facts", {})
            a = vf.get(c["field"])
            if isinstance(a, str) and isinstance(c.get("value"), str):
                vals.append({"condition": c["id"], "actual": a, "expected": c["value"], "relation": "equal" if a.casefold() == c["value"].casefold() else "different",
                             "path": ["variants", idx, "facts", c["field"]], "quote": a})
        rels.append({"item": item["id"], "id": ctx["listing"]["id"], "sku": sku, "member": "router" in raw["title"].casefold(), "preserved_qualifiers": True,
                     "contradictions": [], "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": vals, "bindings": []})
    return {"relations": rels}

def report(label, r, expected):
    ok = "CORRECT" if r["outcome"] == "BUY " + expected else "WRONG" if r["outcome"].startswith("BUY") else "NO-FINISH"
    print(f"   {label:58s} {r['outcome']:11s} [{ok:9s}] steps={r['steps']:2d} q={r['questions']} model_calls={r['model_calls']} tasks={ {k.split('.')[1]: v for k, v in r['tasks'].items()} }")
    return ok

summary = {}
for world_kind in ("P",):
    for cheapest in (False, True):
        for style in ("heldout", "heldout_need", "heldout_other", "heldout_approve", "heldout_wd", "heldout_wd_approve"):
            q = (E.CHEAP if cheapest else "") + E.BASE
            expected = "r07" if cheapest else "r03"
            print(f"== world={world_kind} {'cheapest(global:false)' if cheapest else 'plain'} style={style} expected={expected}")
            for which, agent in AG.items():
                if world_kind == "P":
                    w = World(E.catalog(), q, max_steps=38, shopper=shopper_factory(style))
                    c = E.compiled(q, cheapest=cheapest, global_scope=False)
                    hooks = {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": reply_factory(style)}
                else:
                    fv = world_kind == "T-variant"
                    w = TF6Router(E.catalog(), q, shopper_factory(style), fv)
                    c = tf6_compiled(q, cheapest)
                    if cheapest:
                        c["objective"]["global"] = False
                    hooks = {"observe_hook": tf6_observe(fv), "relation_hook": tf6_relation, "reply_hook": reply_factory(style)}
                r = run(agent, w, c, **hooks)
                summary[(world_kind, cheapest, style, which)] = report(f"[{which}]", r, expected)
                if which in ("S0", "S1"):
                    print("      msgs:", [m[:90] for m in r["messages"]])
print("\nSUMMARY (world, cheapest, style) -> S0 / S1 / S0v3 / S1v1")
keys = sorted({k[:3] for k in summary})
for k in keys:
    print(f"  {str(k):40s} " + " / ".join(summary[k + (w,)] for w in ("S0", "S1", "S0v3", "S1v1")))
