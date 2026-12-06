"""R15 robustness: product-bearing approximate money with malformed compiler fields (constraint quote None / non-str targets)."""
import sys, copy, json
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
import test_single_six_remediation as T6
from test_independent_family_contracts import World, TraceProxy, product
S = "Want a red widget around 100 credits, in stock"
def case(slot, mode):
    world = World(products=[product(price=100)], approval=True)
    world.query = S + ". Ask for approval before buying. Use at most four questions."
    world.shopper = lambda m: "At most 100 credits." if "Budget meaning only." in m else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            d = context.get("validation_error", {})
            if "query" in context and "tools" in context:
                value.update(complete=True, coverage_complete=True)
                value["items"][0]["quote"] = "red widget"
                value["rules"].update(budget=100, budget_strict=False, questions_limit=4)
                value["clauses"] = [{"quote": S, "kind": "hard", "targets": ["1", "color", "budget", "stock"]},
                                    {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
                                    {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]}]
            if isinstance(d, dict) and d.get("reason") == "monetary_relation_verification":
                value.update(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=copy.deepcopy(d["money_debts"]))
                value["clauses"][0] = {"quote": S, "kind": "unresolved", "targets": ["budget"]}
                value["clauses"].append({"quote": "red widget", "kind": "hard", "targets": ["1", "color"] if mode != "str_targets" else "1 color"})
                value["clauses"].append({"quote": "in stock", "kind": "hard", "targets": ["stock"]})
                if mode == "none_quote": value["items"][0]["constraints"][0]["quote"] = None
                if mode == "no_quote": value["items"][0]["constraints"][0].pop("quote", None)
                if mode == "none_item_quote": value["items"][0]["quote"] = None
            return value
    events = []
    client = Proxy("single_precision", world)
    with MP() as mp:
        mp.setattr(A[slot], "ProxyClient", lambda **kw: client)
        ep = world.episode(); A[slot].run_episode(ep, telemetry=events)
    errs = [e.get("error_class") for e in events if e.get("error_class")]
    return ("B" if world.purchases else "-") + str(len(world.calls)) + (" ERR:" + ",".join(errs) if errs else "")
for mode in ("ok", "none_quote", "no_quote", "none_item_quote", "str_targets"):
    print(f"{mode:16}", "  ".join(f"{s}={case(s, mode)}" for s in SLOTS))
