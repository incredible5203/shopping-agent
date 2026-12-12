"""Planner-rewrite fingerprint: how often each agent's questions name the generic property 'size' (sasu PLAN prompt
suggests 'its size'; v0 PLAN prompt drops it and favours listed keys). Race-50, per agent, single- and multi-item."""
import sys, os, pickle, collections, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import q_props
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'itemcount.pkl'), 'rb'))
tab = collections.defaultdict(collections.Counter)
for e in E:
    if e['agent'] not in ('train', 'sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Star'): continue
    band = 'single' if items[e['task']] == 1 else 'multi'
    for si, m, r in e['msgs']:
        if not m: continue
        _, ps = q_props(m)
        tab[(e['agent'], band)]['msgs'] += 1
        tab[(e['agent'], band)]['props'] += len(ps)
        tab[(e['agent'], band)]['size'] += sum(p == 'size' for p in ps)
        tab[(e['agent'], band)]['any_size_word'] += sum('size' in p for p in ps)
for k in sorted(tab):
    c = tab[k]
    print(k, 'msgs', c['msgs'], 'props', c['props'], "'size' exact", c['size'], '(%.1f%% of props)' % (100 * c['size'] / c['props']))
