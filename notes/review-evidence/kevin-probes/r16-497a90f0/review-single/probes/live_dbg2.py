import sys; sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
slot = sys.argv[1]
M = A[slot]
orig = M.VerificationFSM.residual_conditions
def wrap(self, text, applied, **kw):
    r = orig(self, text, applied, **kw)
    print("RESIDUAL", repr(text), "->", r, "segments", [c for _,_,c in self.reply_segments(text)])
    for _,_,c in self.reply_segments(text):
        body=c
        print("   material", self.material_clause(body), "handoff", self.scoped_reply_handoff(body, kw.get("question") or {}, kw.get("interpretation") or {}, text, text.find(c)), "speech", self.speech_clause_owner(body, kw.get("question") or {}, kw.get("interpretation") or {}, text, text.find(c)))
    return r
M.VerificationFSM.residual_conditions = wrap
g = goals16.ALL["cola_single"]()
w = live16.LiveWorld(g["query"], g["products"])
m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"])
with MP():
    r = live16.run(w, m, M)
print(r.outcome, r.calls)
