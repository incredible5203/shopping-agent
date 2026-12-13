"""How often a run searched with a price cap, by world and group (races 50-52).

A search tool of a world is a tool some call of which returned three or more listing ids without naming one. A
price-capped search is a call to such a tool with a numeric argument of 50 or more whose key is not a paging key
(page, start, offset, skip, marker, token, cursor). The keys read as caps are printed per world for audit.

usage: python3 -I -B price_cap_use.py <dir with runs5x.pkl>
"""
import collections
import gzip
import json
import os
import re
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

PAGING = re.compile(r'page|start|offset|skip|marker|token|cursor|index|from', re.I)
PID = B.PID
rows = []
capkeys = collections.defaultdict(collections.Counter)
for race, sub in B.RACES.items():
    raw = B.H + sub
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    bodies = []
    for a in sel:
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        for g in json.load(gzip.open(p))['body'].get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                if e and os.path.exists(f):
                    bodies.append((a['agent_name'], json.load(gzip.open(f))['body']))
    search = collections.defaultdict(set)
    for _, b in bodies:
        for step in b.get('interaction') or []:
            for call in step.get('calls') or []:
                if len(set(PID.findall(json.dumps(call.get('observation'))))) >= 3 and not PID.search(json.dumps(call.get('args') or {})):
                    search[b.get('family')].add(call.get('tool_name'))
    for name, b in bodies:
        world = b.get('family')
        n = caps = 0
        first = None
        for si, step in enumerate(b.get('interaction') or []):
            for call in step.get('calls') or []:
                if call.get('tool_name') not in search[world]:
                    continue
                n += 1
                args = call.get('args') or {}
                keys = [k for k, v in args.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 50 and not PAGING.search(k)]
                if keys:
                    caps += 1
                    first = si + 1 if first is None else first
                    for k in keys:
                        capkeys[(race, world)][(call.get('tool_name'), k)] += 1
        rows.append(dict(race=race, world=world, agent=name, task=b['task_id'], passed=bool(b.get('passed')), searches=n, caps=caps, first=first, steps=b.get('step_count') or 0))

shape = {}
import pickle
D = sys.argv[1]
for race in B.RACES:
    for r in pickle.load(open(os.path.join(D, f'runs{race}.pkl'), 'rb')):
        shape[(race, r['task'])] = r['shape']
print('keys read as a price cap, per world (tool, key: calls):')
for (race, world), c in sorted(capkeys.items()):
    print(f"   race {race} {world[:8]}: " + ', '.join(f'{t}.{k}: {n}' for (t, k), n in c.most_common(4)))
mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
for sh in ('one', 'several'):
    print(f'\n== {sh}-item tasks: share of runs with a price-capped search; capped searches per run; first one at step (median) ==')
    print('   race world      train                     sasu_v8                   leaders                   field')
    tot = collections.defaultdict(list)
    for (race, world) in sorted({(r['race'], r['world']) for r in rows}):
        cells = []
        for who in ('train', 'sasu_v8', 'leaders', 'field'):
            rs = [r for r in rows if r['race'] == race and r['world'] == world and shape.get((race, r['task'])) == sh and B.group_of(r['agent']) == who]
            if not rs:
                cells.append(f"{'-':24s}")
                continue
            firsts = [r['first'] for r in rs if r['first']]
            cells.append(f"{mean([r['caps'] > 0 for r in rs]):4.0%} {mean([r['caps'] for r in rs]):4.1f} {('@' + str(int(statistics.median(firsts)))) if firsts else '   -':>5s}          ")
            tot[who] += rs
        print(f"   {race}   {world[:8]}   " + '  '.join(cells))
    print('   pooled         ' + '  '.join(f"{mean([r['caps'] > 0 for r in tot[w]]):4.0%} {mean([r['caps'] for r in tot[w]]):4.1f}                  " for w in ('train', 'sasu_v8', 'leaders', 'field')))
    print('   pass rate with / without a capped search: ' + '; '.join(f"{w} {mean([r['passed'] for r in tot[w] if r['caps'] > 0]):.0%} / {mean([r['passed'] for r in tot[w] if r['caps'] == 0]):.0%}" for w in ('train', 'sasu_v8', 'leaders', 'field')))
