"""Curlew2 v2 vs sasu_v8 vs train on the same race tasks: outcome, dialogue, search, choice/ending metrics.
Usage: python3 -I -B analyse.py RUNS.pkl [--json OUT]"""
import collections, json, pickle, re, statistics, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_process_probe as P
import shopper_replies as S

AG = ['Curlew2', 'sasu_v8', 'train']
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/beh')
from common import prepare
runs, by_task, vocab, spread, held, shape, accepted = prepare(sys.argv[1])
accepted = {t: set().union(set(), *[r['order'] for r in g if r['passed'] and r['placed']]) for t, g in by_task.items()}
order_pass = {t: any(r['passed'] and r['placed'] for r in g) for t, g in by_task.items()}
field_pass = {t: sum(r['passed'] for r in g) / len(g) for t, g in by_task.items()}


def per_run(r):
    qs = [P.asked_properties(m) for m, _ in r['pairs']]
    qn = [len(q) for q in qs if q]
    named = set().union(set(), *qs)
    queries = r['queries']
    perq = collections.Counter(q for q, d, _ in queries)
    th = held[r['task']]
    return {
        'msgs': len(r['pairs']), 'questions': len(qn), 'single': sum(1 for n in qn if n == 1), 'stacked': sum(1 for n in qn if n > 1),
        'props_per_q': (sum(qn) / len(qn)) if qn else 0, 'distinct_props': len(named),
        'heard': len(r['heard']), 'heard_held': len(r['heard'] & th), 'held': len(th),
        'any_heard': bool(r['heard']), 'all_held': bool(th) and th <= r['heard'],
        'searches': r['roles'].get('search', 0), 'paged': sum(1 for _, _, p in queries if p),
        'distinct_queries': len(perq), 'deepest': max(perq.values(), default=0),
        'viewed': len(r['opened']), 'view_calls': r['roles'].get('view', 0) + r['roles'].get('compare', 0),
        'seen': len(r['seen']), 'cart_set': r['roles'].get('cart_set', 0), 'buy_calls': r['roles'].get('buy', 0),
        'steps': r['steps'] or 0, 'tool_calls': r['tool_calls'] or 0,
    }


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float('nan')


def med(xs):
    xs = list(xs)
    return statistics.median(xs) if xs else float('nan')


out = {}
print('race file', sys.argv[1])
print('tasks', len(by_task), collections.Counter(shape.values()))
for name in AG:
    mine = [r for r in runs if r['agent'] == name]
    for part in ('all', 'one', 'several'):
        g = [r for r in mine if part == 'all' or shape[r['task']] == part]
        m = [per_run(r) for r in g]
        cls = collections.Counter(c for r in g for c in r['classes'])
        ncls = sum(cls.values())
        decl = [r for r in g if r['termination'] == 'declined']
        wrong_decl = [r for r in decl if not r['passed'] and order_pass[r['task']]]
        cat = collections.Counter(r['category'] for r in g)
        row = {
            'runs': len(g), 'pass': mean(r['passed'] for r in g),
            'msgs': mean(x['msgs'] for x in m), 'questions': mean(x['questions'] for x in m),
            'single_share': sum(x['single'] for x in m) / max(1, sum(x['single'] + x['stacked'] for x in m)),
            'props_per_q': mean(x['props_per_q'] for x in m if x['questions']),
            'distinct_props': mean(x['distinct_props'] for x in m),
            'heard': mean(x['heard'] for x in m), 'heard_held': mean(x['heard_held'] for x in m),
            'any_heard': mean(x['any_heard'] for x in m),
            'all_held_share_of_runs_with_held': mean(x['all_held'] for x in m if x['held']),
            'held_coverage': sum(x['heard_held'] for x in m) / max(1, sum(x['held'] for x in m)),
            'reply_classes': {k: round(v / ncls, 3) for k, v in cls.most_common()},
            'searches': mean(x['searches'] for x in m), 'paged': mean(x['paged'] for x in m),
            'distinct_queries': mean(x['distinct_queries'] for x in m), 'deepest_median': med(x['deepest'] for x in m),
            'viewed': mean(x['viewed'] for x in m), 'view_calls': mean(x['view_calls'] for x in m),
            'cart_set': mean(x['cart_set'] for x in m), 'buy_calls': mean(x['buy_calls'] for x in m),
            'steps_mean': mean(x['steps'] for x in m), 'steps_median': med(x['steps'] for x in m), 'steps_max': max(x['steps'] for x in m),
            'declines': len(decl), 'declines_passed': sum(r['passed'] for r in decl), 'wrong_declines': len(wrong_decl),
            'categories': dict(cat.most_common()),
            'termination': dict(collections.Counter(r['termination'] for r in g)),
        }
        out[(name, part)] = row
for part in ('all', 'one', 'several'):
    print(f'\n=== {part} tasks')
    keys = list(out[(AG[0], part)].keys())
    for k in keys:
        vals = [out[(n, part)][k] for n in AG]
        if isinstance(vals[0], float):
            print(f'  {k:34s} ' + '  '.join(f'{n[:8]:>8s} {v:7.3f}' for n, v in zip(AG, vals)))
        else:
            print(f'  {k:34s} ' + ' | '.join(f'{n[:8]}: {v}' for n, v in zip(AG, vals)))

# task table
print('\n=== per task: passes out of runs (Curlew2 / sasu_v8 / train), field pass share, shape')
tt = {}
for t, g in sorted(by_task.items()):
    c = {n: [r['passed'] for r in g if r['agent'] == n] for n in AG}
    tt[t] = c
only_c = [t for t, c in tt.items() if any(c['Curlew2']) and not any(c['sasu_v8']) and not any(c['train'])]
c_more = [t for t, c in tt.items() if sum(c['Curlew2']) > max(sum(c['sasu_v8']), sum(c['train']))]
c_less = [t for t, c in tt.items() if sum(c['Curlew2']) < max(sum(c['sasu_v8']), sum(c['train']))]
lost_c = [t for t, c in tt.items() if not any(c['Curlew2']) and (any(c['sasu_v8']) or any(c['train']))]
vs = {}
for other in ('sasu_v8', 'train'):
    w = sum(max(0, sum(c['Curlew2']) - sum(c[other])) for c in tt.values())
    l = sum(max(0, sum(c[other]) - sum(c['Curlew2'])) for c in tt.values())
    wt = sum(1 for c in tt.values() if sum(c['Curlew2']) > sum(c[other]))
    lt = sum(1 for c in tt.values() if sum(c['Curlew2']) < sum(c[other]))
    vs[other] = (wt, lt, w, l)
    print(f'  Curlew2 vs {other}: tasks Curlew2 passes more {wt}, fewer {lt}; run-pass surplus +{w} / -{l}')
    for part in ('one', 'several'):
        wt = sum(1 for t, c in tt.items() if shape[t] == part and sum(c['Curlew2']) > sum(c[other]))
        lt = sum(1 for t, c in tt.items() if shape[t] == part and sum(c['Curlew2']) < sum(c[other]))
        w = sum(max(0, sum(c['Curlew2']) - sum(c[other])) for t, c in tt.items() if shape[t] == part)
        l = sum(max(0, sum(c[other]) - sum(c['Curlew2'])) for t, c in tt.items() if shape[t] == part)
        print(f'      {part:8s} tasks more {wt}, fewer {lt}; run passes +{w} / -{l}')
print(f'  tasks passed by Curlew2 (>=1 run) and by neither sasu_v8 nor train: {len(only_c)}')
for t in only_c:
    print(f'     {t} {shape[t]:7s} C={sum(tt[t]["Curlew2"])}/2 field pass {field_pass[t]:.0%} held={sorted(held[t])}')
print(f'  tasks passed by sasu_v8 or train but by no Curlew2 run: {len(lost_c)}')
for t in lost_c:
    print(f'     {t} {shape[t]:7s} S={sum(tt[t]["sasu_v8"])}/2 T={sum(tt[t]["train"])}/2 field pass {field_pass[t]:.0%} held={sorted(held[t])}')
if '--json' in sys.argv:
    json.dump({'only_c': only_c, 'lost_c': lost_c, 'c_more': c_more, 'c_less': c_less, 'shape': shape,
               'metrics': {f'{a}|{p}': v for (a, p), v in out.items()}, 'held': {t: sorted(v) for t, v in held.items()},
               'tt': tt}, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1, default=str)
