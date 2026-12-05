import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, ScriptedModel, tf6_contract, run
A = lib.agents()
for slot in ("S0", "S1"):
    with lib.MP():
        w = World(); r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
        print(slot, r.outcome, r.steps, r.calls, sorted(set(r.blocked)), [e for e in r.events if e.get('event')=='episode'][-1:])
