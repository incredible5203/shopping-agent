"""Run SINGLE via VerificationFSM directly (same responder as run_single.py) and
introspect why finish() never commits after the run loop exits."""
import json, sys
sys.argv = ["run_single.py"] + sys.argv[1:4]
src = open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/single/run_single.py").read().split("mod = h.load_agent")[0]
g = {"__name__": "introspect"}
exec(compile(src, "run_single", "exec"), g)
h = g["h"]
mod = h.load_agent(sys.argv[1], "single_introspect")
h.ROUTER.world = h.World(g["TASK"])
h.ROUTER.responder = g["responder"]
tel = []
m = mod.VerificationFSM(h.problem(g["TASK"], g["VARIANT"]), mod.InferenceModelPolicy(), tel)
m.run()
w = h.ROUTER.world
print("steps", w.steps, "outcome", w.outcome, [c["name"] for c in w.calls])
print("money_unit", repr(m.rules.get("money_unit")), "budget", m.rules.get("budget"))
for key, l in m.listings.items():
    item = next(iter(m.items.values()))
    print(" listing", key, "price", l.price, "currency", repr(l.currency), "stock", l.stock, "check", m.check(item, l)["conditions"],
          "total", m.total([(item, l, 1)]))
opts = m.proposals(allow_member_unknown=True)
print("proposals", [(r, [(p.identifier) for _, p, _ in lines]) for r, lines in opts][:3])
if opts:
    lines = opts[0][1]
    print("optimum_ready", m.optimum_ready(lines), "coverage", {k: len(v["ids"]) for k, v in m.coverage.items()}, "discovered", len(m.discovered))
    print("pending_blocks", m.pending_blocks(lines), "pending keys", list(m.pending)[:5])
    print("cart_known", m.cart_known, "cart", m.cart, "quotes", len(m.quotes), "dead_ends", len(m.payable_dead_ends))
    buy = m.tool("buy")
    print("buy tool", buy and buy["name"], "scope_ok", buy and m.purchase_scope_restrictions(buy), "one_unit", buy and m.one_unit_contract(buy), "checkout_contract", buy and m.cart_checkout_contract(buy))
    print("duty before_buy", m.duty("before_buy", lines))
print("last events", [e for e in tel if e.get("event") == "blocked"][-6:])
