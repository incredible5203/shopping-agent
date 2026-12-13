import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Several-item tasks: distinct items named in a run's questions ("... for the <item>?") against the task's most common
order size; and messages left for items.
Usage: python3 -I -B items_cov.py RUNS.pkl [...]"""
import collections, re
from common import *
IT = re.compile(r'for (?:the |your |each )?(.+?)\?', re.I)
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    size = {}
    for t, g in by_task.items():
        s = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = s.most_common(1)[0][0] if s else 0
    print('==', path)
    for a in AG:
        c = collections.Counter()
        for r in runs:
            if r['agent'] != a or shape[r['task']] != 'several': continue
            items = {m.group(1).lower().strip() for msg, _ in r['pairs'] for m in [IT.search(msg.split('?')[0] + '?')] if m}
            k = size[r['task']]
            c['runs'] += 1; c['items'] += len(items); c['k'] += k; c['msgs'] += len(r['pairs'])
            c['covered'] += len(items) >= k
        n = c['runs']
        print(f'  {a:8s} several-item runs {n}: distinct items named {c["items"] / n:.2f} vs order lines {c["k"] / n:.2f}, messages {c["msgs"] / n:.2f}; runs naming at least as many items as order lines {c["covered"] / n:.0%}')
