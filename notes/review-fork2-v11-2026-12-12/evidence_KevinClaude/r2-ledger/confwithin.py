"""Within-agent counterfactual: same agent, same multi-item task, same message index, the two runs asked different texts.
Cross-tab whether each names a held property vs the reply kinds. Tests whether naming flips the agent's draw."""
import sys, os, pickle, collections, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import CONFUSED, PACING, NOPREF, q_props
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'itemcount.pkl'), 'rb'))
H = pickle.load(open(os.path.join(HERE, 'held50.pkl'), 'rb'))['held']
def kind(r):
    if r is None: return '-'
    if PACING.search(r): return 'PACE'
    if CONFUSED.search(r): return 'CONF'
    if NOPREF.search(r): return 'NOPREF'
    return 'REV'
by = collections.defaultdict(dict)
for e in E: by[(e['agent'], e['task'])][e['run']] = e
tab = collections.Counter()
for (ag, t), d in by.items():
    if items[t] < 2 or 0 not in d or 1 not in d: continue
    a, b = d[0]['msgs'], d[1]['msgs']
    for k in range(min(len(a), len(b))):
        ma, ra = a[k][1], a[k][2]; mb, rb = b[k][1], b[k][2]
        if ma is None or mb is None or ma.strip() == mb.strip(): continue
        na = bool(set(q_props(ma)[1]) & H[t]); nb = bool(set(q_props(mb)[1]) & H[t])
        if na and not nb: key = ('named vs not', kind(ra), kind(rb))
        elif nb and not na: key = ('named vs not', kind(rb), kind(ra))
        else: key = ('both named' if na else 'neither named', *sorted((kind(ra), kind(rb))))
        tab[key] += 1
for k in sorted(tab): print(k, tab[k])
