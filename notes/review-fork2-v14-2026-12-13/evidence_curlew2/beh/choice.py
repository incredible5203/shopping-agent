import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Choice: one-item runs that ordered a listing which is not one another agent passed with, while that accepted listing
had been shown/opened in the run. Price of the order against the accepted listing. And not_the_best_option counts.
Usage: python3 -I -B choice.py RUNS.pkl [...]"""
import collections, json, re
from common import *
PRICEK = re.compile(r'price|fee|charge|cost', re.I)
STR = re.compile(r'id: (p-[0-9a-f]{12}) \|.*?\| price: (\d+)')


def prices(r):
    out = {}
    def walk(o):
        if isinstance(o, dict):
            pid = next((v for v in o.values() if isinstance(v, str) and re.fullmatch(r'p-[0-9a-f]{12}', v)), None)
            pr = next((v for k, v in o.items() if PRICEK.search(k) and isinstance(v, int) and not isinstance(v, bool) and not re.search(r'due|total|subtotal|amount', k)), None)
            if pid and pr is not None:
                out.setdefault(pid, pr)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
        elif isinstance(o, str):
            for pid, pr in STR.findall(o):
                out.setdefault(pid, int(pr))
    for role, name, a, obs, m, rep in r['calls']:
        if role in ('search', 'view', 'compare'):
            walk(obs)
    return out


for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for a in AG:
        c = collections.Counter(); rows = []
        for r in runs:
            if r['agent'] != a or shape[r['task']] != 'one' or not r['placed']: continue
            acc = set().union(set(), *[x['order'] for x in by_task[r['task']] if x['agent'] != a and x['passed'] and x['placed']])
            if not acc or r['order'] & acc: continue
            reach = 'opened' if r['opened'] & acc else 'shown' if r['seen'] & acc else 'never shown'
            pr = prices(r)
            mine = [pr.get(i) for i in r['order']]
            theirs = [pr.get(i) for i in acc & r['seen']]
            rel = 'n/a'
            if mine and theirs and None not in mine and any(t is not None for t in theirs):
                mp = sum(mine); tp = min(t for t in theirs if t is not None)
                rel = 'order cheaper' if mp < tp else 'order pricier' if mp > tp else 'same price'
            c[(reach, rel, r['category'])] += 1
        print(f'  {a:8s} one-item orders without an accepted listing, by reach of the accepted one, order price vs it, label:')
        for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
            print(f'       {v:3d}  {k}')
