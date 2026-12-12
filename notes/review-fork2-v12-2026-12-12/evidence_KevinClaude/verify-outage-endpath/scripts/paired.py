"""train v2 race 51: Crucible (5CAQAgXx) vs tao.bot (5E2LP6En) per task outcome; mark tasks with the note->immediate checkout."""
import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *
from rebuy_indep import BUY, notes_of

res = {}
seq = {}
for name, ver, val, it, b in runs('51', TRAIN2):
    v = (val or '')[:8]
    res[(b['task_id'], v)] = (b['passed'], b.get('failure_category'), b.get('termination_code'), b['step_count'])
    calls = [(s['step_index'], c) for s in b.get('interaction') or [] for c in s.get('calls') or []]
    for k, (i, c) in enumerate(calls):
        o = c.get('observation')
        if c['tool_name'] in BUY['51'] and isinstance(o, dict) and 'refusal' in o and k + 1 < len(calls) and calls[k + 1][1]['tool_name'] in BUY['51']:
            o2 = calls[k + 1][1].get('observation')
            seq[(b['task_id'], v)] = ('note-free' if not notes_of(o2) else 'with-note')
tasks = sorted({t for t, _ in res})
tab = collections.Counter()
for t in tasks:
    c = res.get((t, '5CAQAgXx')); o = res.get((t, '5E2LP6En'))
    tab[(c[0], o[0])] += 1
    if c[0] and not o[0]:
        print('crucible pass, tao.bot fail:', t, 'tao.bot', o, 'path' if (t, '5E2LP6En') in seq else '', seq.get((t, '5E2LP6En'), ''))
    if o[0] and not c[0]:
        print('tao.bot pass, crucible fail:', t, 'crucible', c)
print({f'crucible {"P" if a else "F"} / tao.bot {"P" if b else "F"}': n for (a, b), n in sorted(tab.items())})
print('totals: crucible', sum(1 for t in tasks if res[(t, "5CAQAgXx")][0]), 'tao.bot', sum(1 for t in tasks if res[(t, "5E2LP6En")][0]))
print('path cases', seq)
