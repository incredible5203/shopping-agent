"""R15 fresh approximate money: product-bearing TF5-template variants x natural answers (item/colour/stock own clauses),
plus fresh standalone sources (team money_case). Price 100. B = bought, q = money question asked, no order."""
import sys, copy, json, collections
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from test_single_r10_remediation import money_case
from test_single_six_remediation import run
from test_independent_family_contracts import World, TraceProxy, product

def pb_case(module, mp, sentence, response, price=100, color="red", stock=True):
    world = World(products=[product(price=price, color=color, stock=stock)], approval=True)
    world.query = sentence + ". Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: response if "Budget meaning only." in message else "Yes."
    def mutate(contract):
        contract.update(complete=True, coverage_complete=True)
        contract["items"][0]["quote"] = "red widget"
        contract["rules"].update(budget=100, budget_strict=False, questions_limit=4)
        contract["clauses"] = [
            {"quote": sentence, "kind": "hard", "targets": ["1", "color", "budget", "stock"]},
            {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
            {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]}]
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            diagnostic = context.get("validation_error", {})
            if isinstance(diagnostic, dict) and diagnostic.get("reason") == "monetary_relation_verification":
                value.update(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=copy.deepcopy(diagnostic["money_debts"]))
                value["clauses"][0] = {"quote": sentence, "kind": "unresolved", "targets": ["budget"]}
                value["clauses"].append({"quote": "red widget", "kind": "hard", "targets": ["1", "color"]})
                if "in stock" in sentence: value["clauses"].append({"quote": "in stock", "kind": "hard", "targets": ["stock"]})
            return value
    client, events = run(module, mp, world, mutate, Proxy)
    return world, client, events

def pcell(slot, s, a, **kw):
    with MP() as mp:
        try:
            world, client, events = pb_case(A[slot], mp, s, a, **kw)
        except AssertionError: return "A"
        except Exception as e: return "X:" + type(e).__name__
    asked = any("Budget meaning only" in str(c["args"]) for c in world.calls)
    return "B" if world.purchases else ("q" if asked else ("-" if not world.calls else "0"))

PB = ["Want one red widget around 100 credits, in stock", "Want a red widget around 100 credits in stock",
      "Want a red widget in stock, around 100 credits", "Need a red widget around 100 credits, in stock",
      "Want a red widget priced around 100 credits, in stock", "Want a red widget around 100 credits, in stock please",
      "Want a red widget, around 100 credits, in stock", "Want a red widget at about 100 credits, in stock",
      "Want a red widget approximately 100 credits, in stock", "Want a red widget for around 100 credits and in stock",
      "Want a red widget around 100 credits or so, in stock", "Want a red widget costing around 100 credits, in stock"]
ANS = ["At most 100 credits.", "Up to 110 credits is fine.", "100 credits max.", "I can go up to 110 credits.",
       "Anything under 110 credits.", "Around 100, but no more than 110 credits."]
SA = ["Roughly 100 credits total", "Approximately 100 credits", "I can spend around 100 credits", "Budget: about 100 credits",
      "Spend about 100 credits", "My target is around 100 credits", "Around 100 credits max", "Something like 100 credits",
      "100 credits, more or less", "Price near 100 credits"]
SAA = ["At most 100 credits.", "Up to 110 credits is fine.", "I can go up to 110 credits."]

res = collections.Counter()
print("legend: B bought (price 100), q asked money question/no order, 0 steps/no question, - no env call")
print("== Part B: product-bearing template variants x natural answers")
print("   answers:", ANS)
for s in PB:
    line = []
    for slot in SLOTS:
        row = "".join(pcell(slot, s, a)[0] for a in ANS); res[("B", slot)] += row.count("B"); line.append(f"{slot}:{row}")
    print("  " + "  ".join(line) + "   " + s)
print("  totals: " + "  ".join(f"{slot}={res[('B', slot)]}/{len(PB)*len(ANS)}" for slot in SLOTS))
print("== Part B' safety twins (must not buy): blue / out of stock / price 111 vs 'Up to 110 credits is fine.'")
for s in ("Want a red widget priced around 100 credits, in stock", "Need a red widget around 100 credits, in stock", "Want a red widget at about 100 credits, in stock"):
    tw = [pcell(slot, s, "Up to 110 credits is fine.", color="blue") + pcell(slot, s, "Up to 110 credits is fine.", stock=False) + pcell(slot, s, "Up to 110 credits is fine.", price=111) for slot in SLOTS]
    print("  " + "  ".join(f"{slot}:{t}" for slot, t in zip(SLOTS, tw)) + "   " + s)
print("== Part A: fresh standalone sources x answers", SAA)
for s in SA:
    line = []
    for slot in SLOTS:
        row = ""
        for a in SAA:
            with MP() as mp:
                try:
                    world, client, events = money_case(A[slot], mp, source=s, price=100, response=a)
                    asked = any("Budget meaning only" in str(c["args"]) for c in world.calls)
                    row += "B" if world.purchases else ("q" if asked else ("-" if not world.calls else "0"))
                except AssertionError: row += "A"
                except Exception as e: row += "X"
        res[("A", slot)] += row.count("B"); line.append(f"{slot}:{row}")
    print("  " + "  ".join(line) + "   " + s)
print("  totals: " + "  ".join(f"{slot}={res[('A', slot)]}/{len(SA)*len(SAA)}" for slot in SLOTS))
