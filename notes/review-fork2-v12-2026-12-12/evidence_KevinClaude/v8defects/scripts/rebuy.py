"""M9 detail: a checkout note followed directly by another checkout (no view, cart, search or message between)."""
import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from notes_classify import classify  # noqa
eps = load()
rows = collections.Counter()
for e in eps:
    g = who(e)
    st = e['steps']
    for k, s in enumerate(st):
        if ROLE.get(s['tool']) == 'buy' and s['notes'] and k + 1 < len(st) and ROLE.get(st[k + 1]['tool']) == 'buy':
            n2 = st[k + 1]
            cls = '+'.join(sorted({c for n in s['notes'] for c in classify(n)}))
            rows[(e['race'], g, e['validator'][:8])] += 1
            if g != 'field' or True:
                print(e['race'], g, e['agent'], e['validator'][:8], e['task'], 'step', s['i'], '/', e['nsteps'], cls, '| next buy notes:', bool(n2['notes']), '| outcome', e['passed'], e['cat'], e['term'], '| issues', len(e['issues']))
print()
for k, v in sorted(rows.items()):
    print(k, v)
