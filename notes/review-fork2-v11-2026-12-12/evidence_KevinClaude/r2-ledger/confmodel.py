"""Does a multi-item message get a confused reply more often when it names no held-back property?
held(task) = properties named in >=2 non-confused, non-pacing replies across all 14 agents (round-1 dialog.py rule).
Reported per agent and pooled, for race-50 multi-item tasks; MEASURED."""
import sys, os, pickle, collections, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import CONFUSED, PACING, NOPREF, q_props
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'itemcount.pkl'), 'rb'))
def kind(r):
    if r is None: return '-'
    if PACING.search(r): return 'PACE'
    if CONFUSED.search(r): return 'CONF'
    if NOPREF.search(r): return 'NOPREF'
    return 'reply'
bytask = collections.defaultdict(list)
for e in E: bytask[e['task']].append(e)
vocab = {}
for t, g in bytask.items():
    v = set()
    for e in g:
        for si, m, r in e['msgs']:
            _, ps = q_props(m); v.update(p for p in ps if 2 < len(p) < 40)
    vocab[t] = sorted(v, key=len, reverse=True)
def named(text, t):
    low = (text or '').lower(); out = set(); taken = []
    for p in vocab[t]:
        if re.search(r'\b' + re.escape(p) + r'\b', low) and not any(p in q for q in taken):
            out.add(p); taken.append(p)
    return out
held = {}
for t, g in bytask.items():
    c = collections.Counter(p for e in g for si, m, r in e['msgs'] if kind(r) == 'reply' for p in named(r, t))
    held[t] = {p for p, n in c.items() if n >= 2}
pickle.dump({'held': held, 'vocab': vocab}, open(os.path.join(HERE, 'held50.pkl'), 'wb'))
tab = collections.defaultdict(collections.Counter)
for e in E:
    if items[e['task']] < 2: continue
    for k, (si, m, r) in enumerate(e['msgs']):
        if m is None: continue
        _, ps = q_props(m)
        nh = bool(set(ps) & held[e['task']])
        key = 'names held' if nh else 'no held named'
        tab[('ALL', key)][kind(r)] += 1
        if e['agent'] in ('train', 'sasu_v8', 'Star', 'ORO8', 'WinWinWin', 'Tidewater', 'MINATO'):
            tab[(e['agent'], key)][kind(r)] += 1
for key in sorted(tab):
    c = tab[key]; n = sum(c.values())
    print(key, n, 'CONF %.0f%%' % (100 * c['CONF'] / n), 'reveal-ish %.0f%%' % (100 * c['reply'] / n), dict(c))
