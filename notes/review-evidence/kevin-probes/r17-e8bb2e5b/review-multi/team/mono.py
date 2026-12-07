import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/gates')
from common17 import *
for s in range(5, 16):
    w = L.LiveWorld('t-56b3551396', max_steps=s, search='complete', terminal='wesley')
    r, _ = team_run('M0v20', w)
    print(s, r.verdict.category, len(w.calls), [c['name'][:8] + ('*' if c['args'].get('token_token') else '') for c in w.calls], last_stop(r), len(w.messages))
