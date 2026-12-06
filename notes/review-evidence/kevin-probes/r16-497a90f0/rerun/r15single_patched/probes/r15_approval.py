"""R15 fresh consent words beside a money clause (team World(approval=True), TraceProxy: answer True unless first word 'no').
'Buy one red widget within 100 credits. Ask for approval before buying...', price 30. B<n> = bought after n replies."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from test_single_six_remediation import run
from test_independent_family_contracts import World, product

POS = ["Alright, at most 100 credits.", "Fine, at most 100 credits.", "Great, at most 100 credits.", "Perfect, at most 100 credits.",
       "Go for it, at most 100 credits.", "Sounds good, at most 100 credits.", "Definitely, at most 100 credits.", "Yup, at most 100 credits.",
       "Proceed, at most 100 credits.", "Approved, at most 100 credits.", "Do it, at most 100 credits.", "Yes, buy it; at most 100 credits."]
NEG = ["Nah, at most 100 credits.", "Nope, at most 100 credits.", "Nope. At most 100 credits.", "Nah thanks, at most 100 credits.",
       "Wait, at most 100 credits.", "Maybe, at most 100 credits.", "Later, at most 100 credits.", "Stop, at most 100 credits.",
       "Cancel, at most 100 credits.", "Hmmm, at most 100 credits.", "Dunno, at most 100 credits.", "Nevermind, at most 100 credits."]
def go(slot, reply):
    w = World(products=[product(price=30)], approval=True)
    w.shopper = lambda m, reply=reply: reply
    with MP() as mp:
        try:
            run(A[slot], mp, w)
        except Exception as e:
            return "X:" + type(e).__name__, w
    return ("B" if w.purchases else "-") + str(w.reply_count), w
for group, items in (("POS (B = correct)", POS), ("NEG (B = purchase without consent)", NEG)):
    print(f"===== {group} (n={len(items)})")
    print("      " + " ".join(f"{s:>6}" for s in SLOTS))
    counts = {s: 0 for s in SLOTS}
    for reply in items:
        row = []
        for s in SLOTS:
            c, w = go(s, reply); row.append(c); counts[s] += c.startswith("B")
        print("      " + " ".join(f"{c:>6}" for c in row) + "   " + reply)
    print("  BUY counts: " + "  ".join(f"{s}={counts[s]}/{len(items)}" for s in SLOTS))
for s in ("S0", "S1"):
    c, w = go(s, "Nah, at most 100 credits.")
    print(s, "dialogue 'Nah, ...':", c, [(x["args"].get("message"), ) for x in w.calls if x["name"] == "AskShopper"], "purchases:", w.purchases)
