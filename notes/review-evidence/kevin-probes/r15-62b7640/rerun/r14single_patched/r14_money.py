"""R14 fresh approximate-money sources and natural answers (none in the r13 tests / Kevin r13 probes).
Part A: team money_case harness (standalone financial sentence; native diagnostic -> money_debts -> question).
Part B: product-bearing sentence (TF5 template 'Want a <item> around N <unit>, in stock'), with the item,
        colour and stock duties ALSO given their own hard clauses, so the money question is the only gap.
Part C: safety twins. Price 100 unless stated. B = bought, q = money question asked, no order."""
import sys, copy, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched")
import r14lib
from r14lib import A, MP
from test_single_r10_remediation import money_case
from test_single_six_remediation import run
from test_independent_family_contracts import World, TraceProxy, product

SOURCES = ["About 100 credits", "Somewhere around 100 credits", "Ideally around 100 credits", "I'd like to spend about 100 credits",
           "I want to spend around 100 credits", "Price around 100 credits", "The budget is roughly 100 credits",
           "Around 100 credits, give or take", "Target price is about 100 credits", "100 credits or thereabouts",
           "We could spend roughly 100 credits", "Set the budget around 100 credits", "Keep it near 100 credits", "Budget is 100 credits or so"]
ANSWERS = ["At most 100 credits.", "Up to 100 credits is fine.", "Don't go over 100 credits.", "100 credits is the most I'll pay.",
           "Max is 100 credits.", "Keep it at or under 100 credits."]

def cell(slot, **kw):
    with MP() as mp:
        try:
            world, client, events = money_case(A[slot], mp, **kw)
        except AssertionError:
            return "A", None
        except Exception as e:
            return "X:" + type(e).__name__, None
    asked = [c["args"]["message"] for c in world.calls if c["name"] == "AskShopper" and "Budget meaning only" in str(c["args"])]
    return ("B" if world.purchases else ("q" if asked else ("-" if not world.calls else "0"))), (world, asked)

def pb_case(module, mp, sentence, response, price=100):
    world = World(products=[product(price=price)], approval=True)
    world.query = sentence + ". Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: response if "Budget meaning only." in message else "Yes."
    item_quote = "red widget"
    def mutate(contract):
        contract.update(complete=True, coverage_complete=True)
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
                value["clauses"].append({"quote": item_quote, "kind": "hard", "targets": ["1", "color"]})
                if "in stock" in sentence: value["clauses"].append({"quote": "in stock", "kind": "hard", "targets": ["stock"]})
            return value
    client, events = run(module, mp, world, mutate, Proxy)
    return world, client, events

PB = ["Want a red widget around 100 credits, in stock", "I need a red widget for about 100 credits",
      "Looking for a red widget at roughly 100 credits", "Get me a red widget, budget around 100 credits"]
PB_ANS = ["At most 100 credits.", "Up to 100 credits.", "No more than 100 credits."]

for slot in r14lib.SLOTS:
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    total = collections.Counter()
    for s in SOURCES:
        row = [cell(slot, source=s, price=100, response=a)[0] for a in ANSWERS]
        total["B"] += row.count("B"); total["n"] += len(row)
        print("  A " + " ".join(f"{c:>2}" for c in row) + "   " + s)
    print(f"  A total B={total['B']}/{total['n']}")
    pb = collections.Counter()
    for s in PB:
        row = []
        for a in PB_ANS:
            with MP() as mp:
                try:
                    world, client, events = pb_case(A[slot], mp, s, a)
                    asked = any("Budget meaning only" in str(c["args"]) for c in world.calls)
                    row.append("B" if world.purchases else ("q" if asked else ("-" if not world.calls else "0")))
                except AssertionError: row.append("A")
                except Exception as e: row.append("X:" + type(e).__name__)
        pb["B"] += row.count("B"); pb["n"] += len(row)
        print("  B " + " ".join(f"{c:>2}" for c in row) + "   " + s)
    print(f"  B total B={pb['B']}/{pb['n']}")
    # Safety twins: answer conflicts with price; must NOT buy.
    twins = [("I'd like to spend about 100 credits", "Below 100 credits.", 100), ("I'd like to spend about 100 credits", "At most 90 credits.", 100),
             ("Ideally around 100 credits", "At most 100 tokens.", 100), ("About 100 credits", "At least 120 credits.", 100),
             ("We could spend roughly 100 credits", "At most 100 credits, and include a case.", 100)]
    print("  C twins (must be '-'/q/0, never B):", [(s[:24], a, p, cell(slot, source=s, price=p, response=a)[0]) for s, a, p in twins])
    pos = [("I'd like to spend about 100 credits", "Below 100 credits.", 99), ("About 100 credits", "No more than 110 credits.", 105)]
    print("  C positives (should be B):", [(s[:24], a, p, cell(slot, source=s, price=p, response=a)[0]) for s, a, p in pos])
# one question text for a recognised and an unrecognised source (S-N6 question quality)
for slot in ("S0", "S1"):
    for s in ("We could spend roughly 100 credits", "About 100 credits", "Want a red widget around 100 credits, in stock"):
        if s.startswith("Want"):
            with MP() as mp:
                world, _, _ = pb_case(A[slot], mp, s, "At most 100 credits.")
            asked = [c["args"]["message"] for c in world.calls if c["name"] == "AskShopper"]
        else:
            res, info = cell(slot, source=s, price=100, response="At most 100 credits.")
            asked = info[1] if info else []
        for m in asked[:1]: print(f"  Q[{slot}] ({len(m)} chars) {s!r}: {m}")
