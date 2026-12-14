"""What an episode had spent when its question plan started, by number of goals (min, median, max), in logged runs.
The plan call is known by the head of KM_PLAN in the agent named (syntax tree only; nothing is run).

usage: python3 -I -B spend_before_plan_kevin.py AGENT_SOURCE RUN_ROOT [RUN_ROOT ...]
"""
import ast
import collections
import glob
import json
import statistics
import sys

t = ast.parse(open(sys.argv[1], encoding='utf-8').read())
c = {n.targets[0].id: n.value.value for n in t.body if isinstance(n, ast.Assign) and len(n.targets) == 1
     and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}
head = c['KM_PLAN'].strip()[:60]
for root in sys.argv[2:]:
    by = collections.defaultdict(list)
    for f in glob.glob(root + '/*/calls.jsonl'):
        spent, done = collections.Counter(), set()
        for line in open(f):
            r = json.loads(line)
            ep = r['episode']
            m = (r.get('request') or {}).get('messages') or []
            x = m[0].get('content') if m else ''
            if isinstance(x, list):
                x = ''.join(p.get('text', '') for p in x if isinstance(p, dict))
            if str(x).strip().startswith(head) and ep not in done:
                done.add(ep)
                by[ep.split(':', 1)[-1].count('+') + 1].append(spent[ep])
            spent[ep] += r.get('cost') or 0
    print(root, {g: (len(v), round(min(v), 4), round(statistics.median(v), 4), round(max(v), 4)) for g, v in sorted(by.items())})
