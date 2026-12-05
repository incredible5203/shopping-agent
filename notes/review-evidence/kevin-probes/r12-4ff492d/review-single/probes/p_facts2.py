"""Follow-up: real TF6 lowercase facts.model='bl22b' vs request 'BL22B' under exact True/False/omitted, hard/soft."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from p_facts import FactsModel, contract, world, run
A = lib.agents()
for slot in ("S0", "S1"):
    for exact in (True, False, None):
        for hard in (True, False):
            c = contract("@product.model")
            cond = c["items"][0]["constraints"][0]; cond["hard"] = hard
            if exact is None: cond.pop("exact")
            else: cond["exact"] = exact
            with lib.MP():
                w = world("bl22b"); r = run(w, FactsModel(w, c), A[slot])
            print(f"{slot} exact={exact!s:5} hard={hard!s:5} catalog=bl22b: {r.outcome:30} steps={r.steps} msgs={w.messages[:1]}")
