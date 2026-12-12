"""Confusion/pacing by message index x width x item-count, per agent (race 50)."""
import sys, os, pickle, collections, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import CONFUSED, PACING, NOPREF
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'itemcount.pkl'), 'rb'))
def kind(r):
    if r is None: return '-'
    if PACING.search(r): return 'PACE'
    if CONFUSED.search(r): return 'CONF'
    if NOPREF.search(r): return 'NOPREF'
    return 'reply'
def width(m):
    mm = re.search(r"[Ww]hat (.+?) would you like", m or '')
    if not mm: return 0
    return len([p for p in re.split(r",\s*(?:or\s+)?|\s+or\s+", mm.group(1)) if p.strip()])
tab = collections.defaultdict(collections.Counter)
for e in E:
    band = 'multi' if items[e['task']] > 1 else 'single'
    for k, (si, m, r) in enumerate(e['msgs']):
        if m is None: continue
        tab[(e['agent'], band, k + 1, min(width(m), 3))][kind(r)] += 1
for ag in ['train', 'sasu_v8', 'Star', 'ORO8']:
    for key in sorted(k for k in tab if k[0] == ag):
        c = tab[key]; n = sum(c.values())
        print(key, n, 'CONF %d' % c['CONF'], 'PACE %d' % c['PACE'], 'NOPREF %d' % c['NOPREF'], 'reply %d' % c['reply'])
