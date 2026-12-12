"""Task-level fingerprint of the v0 PLAN-prompt rewrite: tasks where an agent names the generic property 'size'
in any message (either run), train vs sasu and vs the sasu-derivative cohort. Single-item race-50 tasks. MEASURED."""
import sys, os, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import q_props
from math import comb
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'itemcount.pkl'), 'rb'))
uses = collections.defaultdict(set)
for e in E:
    if items[e['task']] != 1: continue
    for si, m, r in e['msgs']:
        if m and 'size' in q_props(m)[1]: uses[e['agent']].add(e['task'])
single = sorted(t for t in items if items[t] == 1)
def sign(a, b):
    n = a + b; k = min(a, b)
    return min(1, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
for other in ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Star']:
    a = len([t for t in single if t in uses[other] and t not in uses['train']])
    b = len([t for t in single if t in uses['train'] and t not in uses[other]])
    print(f"{other:10s} tasks using 'size': {len(uses[other]):2d}; train {len(uses['train'])}; {other}-only {a}, train-only {b}, sign p={sign(a,b):.3f}")
