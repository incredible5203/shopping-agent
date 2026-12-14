"""Baskets read by the source's own request prompt: goals by the scope the reading gave its one budget.

For finding F2 of the v18 review (f2-root-cause.md). The source's reading has one budget for the order, with a
scope of "total" or "each". The basket replica joins one-item requests, each with its own amount, so no single
total exists. This compares, for the arms that run the source's prompt, the baskets whose reading scoped the
budget as a total with those read as "each" or with no budget, over all basket requests and within the requests
that were read both ways. The arms with the fork's prompt (a limit on each item) are printed beside them.

usage: python3 -I -B source_budget_scope.py ROOT SOURCE_ARMS FORK_ARMS        (arms as comma-separated names)
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
root, source, fork = sys.argv[1].rstrip('/'), sys.argv[2].split(','), sys.argv[3].split(',')
rows = collections.defaultdict(lambda: collections.defaultdict(list))
for run in sorted(glob.glob(root + '/K*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if arm not in source + fork:
        continue
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{ep['task']}.json")) if isinstance(e, dict)]
        brief = next((e.get('brief') for e in trace if e.get('kind') == 'brief'), None) or {}
        d = ((ep.get('verdict') or {}).get('details') or [{}])[0]
        goals = sum(p['category'] == 'correct' for p in d.get('parts') or [])
        scope = 'a total' if (brief.get('budget') is not None and brief.get('budget_scope') != 'each') else 'each, or no budget'
        rows['source' if arm in source else 'fork'][(cell, ep['task'])].append((scope, goals, ep['task'].count('+') + 1, bool(d.get('declined'))))
for side, arms in (('source', source), ('fork', fork)):
    data = rows[side]
    print(f"arms with the {side}'s request prompt ({', '.join(arms)}): {sum(len(v) for v in data.values())} baskets on {len(data)} requests")
    both = {k for k, v in data.items() if len({r[0] for r in v}) == 2}
    for label, keys in (('all requests', set(data)), (f'the {len(both)} requests read both ways', both)):
        out = []
        for scope in ('a total', 'each, or no budget'):
            rs = [r for k in keys for r in data[k] if r[0] == scope]
            g, t = sum(r[1] for r in rs), sum(r[2] for r in rs)
            out.append(f'read as {scope}: {len(rs)} baskets, goals {g}/{t}' + (f' ({g / t:.0%})' if t else '') + f', declined {sum(r[3] for r in rs)}')
        print(f'   {label}: ' + '; '.join(out))
    g, t = sum(r[1] for v in data.values() for r in v), sum(r[2] for v in data.values() for r in v)
    print(f'   all baskets: goals {g}/{t} ({g / t:.0%})')
