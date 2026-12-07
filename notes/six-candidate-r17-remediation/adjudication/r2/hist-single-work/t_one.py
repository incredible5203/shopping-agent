import sys, time, os
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/oro-private-test-deps")
LIVE = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live"
sys.path.insert(0, LIVE)
import lib30 as X
L = X.L
for slot in ("S0", "S1"):
    t = time.time()
    w = X.make_world("t-9bcd8e8a37", unit="team", terminal="direct", search="complete")
    r = X.run(slot, w, X.responder_for(w))
    print(slot, r["verdict"], r["steps"], r["inference"], round(time.time() - t, 2), w.orders)
