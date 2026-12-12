"""Within-task: placed orders with an approval-like message vs without (process-miss share and pass share), races 49-51."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from exposure import ASK, text_args  # noqa
eps = load()
for r in '49 50 51'.split():
    by = collections.defaultdict(lambda: {'ask': [], 'no': []})
    tot = collections.Counter()
    for e in eps:
        if e['race'] != r or e['term'] != 'placed_order':
            continue
        asked = any(ROLE.get(s['tool']) == 'message' and ASK.search(text_args(s) or str(s['msg'] or '')) for s in e['steps'])
        by[e['task']]['ask' if asked else 'no'].append(e)
        tot['placed'] += 1
        tot['placed_with_ask'] += asked
    both = {t: v for t, v in by.items() if v['ask'] and v['no']}
    na = sum(len(v['ask']) for v in both.values()); nn = sum(len(v['no']) for v in both.values())
    pm_a = sum(e['cat'] == 'process_requirement_missed' for v in both.values() for e in v['ask'])
    pm_n = sum(e['cat'] == 'process_requirement_missed' for v in both.values() for e in v['no'])
    ps_a = sum(e['passed'] for v in both.values() for e in v['ask'])
    ps_n = sum(e['passed'] for v in both.values() for e in v['no'])
    print(f"race {r}: placed {tot['placed']}, with an approval-like message {tot['placed_with_ask']}; tasks with both {len(both)}: "
          f"with ask {na} (process miss {pm_a/na:.0%}, passed {ps_a/na:.0%}), without {nn} (process miss {pm_n/nn:.0%}, passed {ps_n/nn:.0%})" if both else f"race {r}: none")
