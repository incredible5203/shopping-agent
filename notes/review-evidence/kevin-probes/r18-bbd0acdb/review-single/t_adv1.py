import json, sys, copy
sys.path.insert(0, ".")
from mut_lib import *
from corpus import *
base = base_haiku()
for name in ["a_drop_hard_5V(complete:true)", "a_checkout_in_before_search_duty", "a_placeholder_search_query", "a_placeholder_add_args(real Luna)", "a_decline_labelled_buy", "a_checkout_as_cart_view"]:
    v = ADVERSARIAL[name]
    body, fin = render(v, base)
    for slot in ["S0", "S1"]:
        world = L.LiveWorld(TASK, search="complete")
        resp = make_responder(world, body, finish=fin)
        res = L.run_engine(L.load_engine(slot, path=ART[slot]), world, resp)
        print(name, slot, res.verdict.category, [(c["name"], c.get("args")) for c in world.calls][:20])
        print("    blocked:", [e.get("reason") for e in res.events if e.get("event") == "blocked"][:6], "msgs:", world.messages[:3])
for name in ["b_code_fence"]:
    body, fin = render(BENIGN[name], base)
    for slot in ["S0", "S1"]:
        r = run(slot, TASK, body, path=ART[slot])
        print(name, slot, r["verdict"], r["orders"])
# base without trolley_contents
b = copy.deepcopy(base); b["tools"] = [t for t in b["tools"] if t["name"] not in ("trolley_contents", "take_from_trolley")]
for slot in ["S0", "S1"]:
    r = run(slot, TASK, b, path=ART[slot]); print("base-minus-trolley-tools", slot, r["verdict"], r["stop"], r["first_blocked"][:2])
