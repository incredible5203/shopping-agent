"""Independent count of heavy-model calls by kind in logged runs, by number of goals (written apart from Wesley's
guard_variants.py). A call's kind is read from the head of its first message, against the agent's own prompt
constants (by syntax tree, the leading literal of a joined constant; nothing is run): review = AUDIT, judge = CHECK_FIT or CHECK, plan = KM_PLAN.

usage: python3 -I -B heavy_calls_kevin.py AGENT_SOURCE RUN_ROOT[,RUN_ROOT...] [RUN_ROOT[,RUN_ROOT...] ...]
"""
import ast
import collections
import glob
import json
import os
import sys

tree = ast.parse(open(sys.argv[1], encoding='utf-8').read())


def lead(v):
    while isinstance(v, ast.BinOp):
        v = v.left
    return v.value if isinstance(v, ast.Constant) else None


c = {n.targets[0].id: lead(n.value) for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
     and isinstance(n.targets[0], ast.Name) and isinstance(lead(n.value), str)}
heads = {kind: [' '.join(c[name].split('STAGE')[0].split('COUNT')[0].split())[:48] for name in names if name in c]
         for kind, names in (('review', ('AUDIT',)), ('judge', ('CHECK_FIT', 'CHECK')), ('plan', ('KM_PLAN',)))}


def kind_of(req):
    m = req.get('messages') or []
    x = m[0].get('content') if m else ''
    if isinstance(x, list):
        x = ' '.join(str(p.get('text') or '') for p in x if isinstance(p, dict))
    h = ' '.join(str(x or '').split())
    for k, hs in heads.items():
        if any(h.startswith(s) for s in hs):
            return k
    return ''


for group in sys.argv[2:]:
    count = collections.Counter()
    eps = collections.Counter()
    seen = set()
    for root in group.split(','):
        for f in sorted(glob.glob(os.path.join(root, '*', 'calls.jsonl'))):
            for line in open(f):
                r = json.loads(line)
                g = r['episode'].split(':', 1)[-1].count('+') + 1
                key = (f, r['episode'])
                if key not in seen:
                    seen.add(key)
                    eps[g] += 1
                k = kind_of(r.get('request') or {})
                if k and r['model'] == c['HEAVY']:
                    count[(g, k)] += 1
    print(f'== {group}')
    for g in sorted(eps):
        print(f"   {g} goals ({eps[g]} episodes): heavy review {count[(g, 'review')]}, heavy judge {count[(g, 'judge')]}, heavy plan {count[(g, 'plan')]}")
