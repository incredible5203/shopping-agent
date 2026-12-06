import json, x0drive
from tasks import encodings
orig = x0drive.Planner.patch
log = []
def patch(self, snap):
    p = orig(self, snap)
    log.append((len(self.w.calls), snap.get('clarifications'), p.get('clarification_results'), snap.get('unresolved', {}).get('reply_conditions')))
    return p
x0drive.Planner.patch = patch
w, reqs, fb, tele = x0drive.run('t-4c419a2ae3', 'x0', encodings('t-4c419a2ae3')['cents'], declare_unit=False)
for s, c, r, u in log[4:9]: print(s, json.dumps(c)[:600], '\n   RES', r, '\n   PENDING', json.dumps(u)[:300])
