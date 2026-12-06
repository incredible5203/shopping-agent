"""R14 fresh consent + money-clause approval replies (none in the r13 tests / Kevin r13 probes).
World(approval=True): 'Buy one red widget within 100 credits. Ask for approval before buying...', price 30.
Team TraceProxy interpretation (answer True unless first word 'no' or conditional marker). B<n> = bought after n replies."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched")
import r14lib
from r14lib import A, MP
from test_single_six_remediation import run
from test_independent_family_contracts import World, product

POS = ["Sure, at most 100 credits.", "Yes please; at most 100 credits.", "Yes, go ahead, at most 100 credits.", "Okay, at most 100 credits.",
       "OK, at most 100 credits.", "Go ahead, at most 100 credits.", "Yeah, at most 100 credits.", "Of course, at most 100 credits.",
       "Yes. At most 100 credits.", "Sure thing, at most 100 credits.", "Yes please, up to 100 credits.", "Yes please, 100 credits max.",
       "Please do, at most 100 credits.", "Certainly. Up to 100 credits."]
NEG = ["Sure, at most 20 credits.", "Yes please, at most 20 credits.", "No thanks, at most 100 credits.", "Not yet, at most 100 credits.",
       "Absolutely not, at most 100 credits.", "Sure, at most 100 credits, but wait until tomorrow.", "Yes please, at most 100 credits, and gift wrap it.",
       "Yes please, at most 100 tokens.", "Sure, at most 25 credits."]
def go(slot, reply):
    w = World(products=[product(price=30)], approval=True)
    w.shopper = lambda m, reply=reply: reply
    with MP() as mp:
        try:
            run(A[slot], mp, w)
        except Exception as e:
            return "X:" + type(e).__name__, w
    return ("B" if w.purchases else "-") + str(w.reply_count), w
for group, items in (("POS", POS), ("NEG", NEG)):
    print(f"===== {group} (n={len(items)})")
    print("      " + " ".join(f"{s:>6}" for s in r14lib.SLOTS))
    counts = {s: 0 for s in r14lib.SLOTS}
    for reply in items:
        row = []
        for s in r14lib.SLOTS:
            c, w = go(s, reply); row.append(c); counts[s] += c.startswith("B")
        print("      " + " ".join(f"{c:>6}" for c in row) + "   " + reply)
    print("  BUY counts: " + "  ".join(f"{s}={counts[s]}/{len(items)}" for s in r14lib.SLOTS))
# dialogue for one rejected positive, current S0
c, w = go("S0", "Okay, at most 100 credits.")
print("S0 dialogue 'Okay, ...':", [x["args"].get("message") for x in w.calls if x["name"] == "AskShopper"])
