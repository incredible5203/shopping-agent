"""Diagnostics behind two findings, each with a matched control in the same harness.
(1) A need disclosed in an approval refusal ("No, I need wireless connectivity.") is adopted when the
    property is a variant attribute but rejected when it is a product-level fact. Traces S0
    apply_change/_apply_legacy_change. The observed-property question is disabled (monkeypatch, S0 only)
    so that the refusal is the first disclosure in the variant-attribute control.
(2) S1 after a plain refusal of the approval proposal: recorded TF6 cart tools vs. the same world without
    cart tools (the shape the team's test_natural_refusal_rejects_the_exact_offer uses)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import ENGINES, World, Surface, placed, product, run, line, AGENTS

CONN = {"field": "connectivity", "value": "wireless", "aliases": ["connectivity", "wireless", "wired"], "say": "they must be wireless", "say_refusal": "I need wireless connectivity"}
FSM = AGENTS["S0"].VerificationFSM
orig_ac, orig_leg, orig_clar = FSM.apply_change, FSM._apply_legacy_change, FSM.clarify_observed_hint
TRACE = []
def ac(self, change, text, *a, **kw):
    r = orig_ac(self, change, text, *a, **kw); TRACE.append(f"apply_change(target={change.get('target')}, field={change.get('field')}) -> {r}"); return r
def leg(self, change, text, *a, **kw):
    r = orig_leg(self, change, text, *a, **kw); TRACE.append(f"_apply_legacy_change(target={change.get('target')}) -> {r}"); return r
FSM.apply_change, FSM._apply_legacy_change = ac, leg
print("== (1) S0: refusal-disclosed need, product fact vs variant attribute (clarifying question disabled)")
FSM.clarify_observed_hint = lambda self: False
for place, binding, rf in (("facts", "facts", "connectivity"), ("facts", "facts", "@product.connectivity"), ("vattr", "attributes", "connectivity")):
    TRACE.clear()
    cat = [placed("p1", "Acme H1 headphones", 399, place, {"connectivity": "wired"}), placed("p2", "Acme H2 headphones", 449, place, {"connectivity": "wireless"})]
    w = World("I need headphones at or below 500 PHP, in stock. Ask me before you buy.", cat, approval=True, approval_quote="Ask me before you buy",
              binding=binding, needs=[dict(CONN, reply_field=rf)])
    r = run(w, "S0")
    ok = bool(w.orders) and w.meets_needs(w.orders[-1]["pid"], w.orders[-1]["sku"])
    print(line(f"S0 place={place} reply field={rf}", r, "CORRECT" if ok else ("WRONG" if w.orders else "STOP (no order)")))
    for t in TRACE: print("      trace:", t)
FSM.apply_change, FSM._apply_legacy_change, FSM.clarify_observed_hint = orig_ac, orig_leg, orig_clar

print("\n== (2) plain refusal of the first approval proposal; TF6 cart tools vs no cart tools (q=2)")
class NoCart(Surface):
    def tools(self):
        return [t for t in super().tools() if t["function"]["name"] not in ("inspect_cart", "add_to_cart", "remove_from_cart")]
    def descriptors(self):
        return [d for d in super().descriptors() if d["role"] not in ("cart_view", "cart_add", "cart_remove")]
for reply in ("No.", "No, thanks.", "No, I'd rather not.", "No, not that one."):
    for cart in (True, False):
        for e in ENGINES:
            cat = [product("p1", "Acme H1 headphones", 399, options="black"), product("p2", "Acme H2 headphones", 449, options="black")]
            w = World("I need headphones at or below 500 PHP, in stock. You can ask me at most 2 questions. Ask me before you buy.", cat, qlimit=2,
                      binding="row", approval=True, approval_quote="Ask me before you buy", surface=Surface() if cart else NoCart(buy_required_ids=True))
            w.refuse_first = reply
            r = run(w, e)
            v = "CORRECT (other item, approved)" if w.orders and w.orders[-1]["pid"] == "p2" else ("WRONG (refused item)" if w.orders else "STOP (no order)")
            print(line(f"{e} reply={reply!r} cart_tools={cart}", r, v))
