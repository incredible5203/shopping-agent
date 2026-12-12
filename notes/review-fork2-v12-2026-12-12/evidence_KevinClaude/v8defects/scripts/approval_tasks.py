"""Tasks where any agent sent an approval-like message (races 49-51), and how train/sasu runs on those tasks ended."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from exposure import ASK, text_args  # noqa
eps = load()
by = collections.defaultdict(list)
for e in eps:
    asked = []
    for s in e['steps']:
        if ROLE.get(s['tool']) == 'message':
            t = text_args(s) or str(s['msg'] or '')
            if ASK.search(t):
                asked.append((t[:110], str(s['reply'] or '')[:80]))
    e['_ask'] = asked
    by[(e['race'], e['task'])].append(e)
for (r, t), runs in sorted(by.items()):
    n = sum(1 for e in runs if e['_ask'])
    if not n:
        continue
    agents = sorted({e['agent'] for e in runs if e['_ask']})
    pa = sum(e['passed'] for e in runs if e['_ask'])
    pn = sum(e['passed'] for e in runs if not e['_ask'])
    nn = sum(1 for e in runs if not e['_ask'])
    print(f"race {r} {t}: runs with an approval-like message {n} (passed {pa}), without {nn} (passed {pn}); agents {agents}")
    for e in runs:
        if e['_ask'] and (who(e) != 'field' or len(agents) <= 3):
            print('     ', who(e), e['agent'], e['cat'], '|', e['_ask'][0][0], '->', e['_ask'][0][1])
    for e in runs:
        if who(e) in ('train_v1', 'train_v2', 'sasu_v8') and not e['_ask']:
            print('      (no ask)', who(e), e['validator'][:8], e['cat'])
