import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from test_single_six_remediation import run
from test_independent_family_contracts import World, product
def go(slot, reply):
    w = World(products=[product(price=30)], approval=True)
    w.shopper = lambda m, reply=reply: reply
    with MP() as mp:
        run(A[slot], mp, w)
    return ("B" if w.purchases else "-") + str(w.reply_count)
for reply in ["Nah.", "Nope.", "Nah", "Nope, not that one.", "Yes.", "Okay.", "Fine.", "Nah, at most 100 credits."]:
    print(f"{reply!r:35}", " ".join(f"{s}={go(s, reply)}" for s in SLOTS))
