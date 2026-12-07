import sys
sys.path[:0] = ["/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live"]
import lib30 as X
L=X.L
TASK="t-6fd2a792df"
w = X.make_world(TASK, unit="team", terminal="direct")
r = X.run("S0", w)
print(r["verdict"], r["compiled"], r["steps"], r["reason"], r["stage"])
import r17_live_gates as G
