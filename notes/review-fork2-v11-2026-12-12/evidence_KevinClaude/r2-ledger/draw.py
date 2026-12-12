"""Is the shopper's confused/pacing draw fixed per (agent, task, message index) regardless of wording?
Within each agent, compare run0 vs run1 at the same message index when the agent's message text differs."""
import sys, os, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from dialog import CONFUSED, PACING, NOPREF
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
def kind(r):
    if r is None: return '-'
    if PACING.search(r): return 'PACE'
    if CONFUSED.search(r): return 'CONF'
    if NOPREF.search(r): return 'NOPREF'
    return 'reply'
by = collections.defaultdict(dict)
for e in E: by[(e['agent'], e['task'])][e['run']] = e
same_msg = collections.Counter(); diff_msg = collections.Counter(); conf_tab = collections.Counter()
for (ag, t), d in by.items():
    if 0 not in d or 1 not in d: continue
    a, b = d[0]['msgs'], d[1]['msgs']
    for k in range(min(len(a), len(b))):
        ma, ra = a[k][1], a[k][2]; mb, rb = b[k][1], b[k][2]
        if ma is None or mb is None: continue
        key = 'identical reply' if ra == rb else 'same kind' if kind(ra) == kind(rb) else 'different kind'
        if ma.strip() == mb.strip(): same_msg[key] += 1
        else:
            diff_msg[key] += 1
            ka, kb = kind(ra), kind(rb)
            if 'CONF' in (ka, kb): conf_tab[('both CONF' if ka == kb else 'one CONF')] += 1
print('within agent, same task+index, SAME message text:', dict(same_msg))
print('within agent, same task+index, DIFFERENT message text:', dict(diff_msg))
print('   of different-text pairs where >=1 reply confused:', dict(conf_tab))
# confusion rate by width across all agents (agent-confounded) and within train/sasu
import re
def width(m):
    mm = re.search(r"[Ww]hat (.+?) would you like", m or '')
    if not mm: return 0
    return len([p for p in re.split(r",\s*(?:or\s+)?|\s+or\s+", mm.group(1)) if p.strip()])
tab = collections.defaultdict(collections.Counter)
for e in E:
    for k, (si, m, r) in enumerate(e['msgs']):
        if m is None: continue
        w = min(width(m), 3)
        tab[('all', w)][kind(r)] += 1
        if e['agent'] in ('train', 'sasu_v8', 'Star', 'ORO8', 'WinWinWin', 'Tidewater'):
            tab[(e['agent'], w)][kind(r)] += 1
for key in sorted(tab, key=str):
    c = tab[key]; n = sum(c.values())
    print(key, n, 'CONF %.1f%%' % (100 * c['CONF'] / n), 'PACE %.1f%%' % (100 * c['PACE'] / n), dict(c))
