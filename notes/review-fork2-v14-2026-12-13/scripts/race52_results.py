"""Race-52 results for train (fork_2 v13), the source (sasu_v8) and the winner (Curlew2).

Reads the public race-52 harvest (problems.json.gz per agent, feedback bodies by
episode id). Prints scores per agent, world and validator, a task-paired
comparison on shared validators, and failure classes per world where the
feedback bodies are harvested.

usage: python3 -I race52_results.py <harvest raw2 dir>
"""
import collections
import glob
import gzip
import json
import os
import sys

ROOT = sys.argv[1]
NAMES = {'train', 'sasu_v8', 'Curlew2'}

sel = json.load(open(os.path.join(ROOT, 'race-selection.json')))['agents']
ids = {a['agent_name']: a['agent_version_id'] for a in sel}
field = [(a['agent_name'], a['race_score'], a['race_rank']) for a in sel]


def runs(aid):
    """Every scored episode of one agent: (validator, task, world, passed, episode id)."""
    p = glob.glob(os.path.join(ROOT, 'race', '*', aid, 'problems.json.gz'))[0]
    body = json.load(gzip.open(p))['body']
    out = []
    for g in body['generated_results']:
        val = g['identity']['validator_hotkey'][:6]
        for it in g['items']['items']:
            out.append((val, it['item_id'], it['family'], it['verdict_status'] == 'passed',
                        it['episode_result_id']))
    return out


def feedback(eid):
    p = os.path.join(ROOT, 'feedback', eid[:2], eid + '.json.gz')
    if not os.path.exists(p):
        return None
    return json.load(gzip.open(p))['body']


R = {n: runs(ids[n]) for n in sorted(NAMES)}
worlds = sorted({r[2] for n in R for r in R[n]})

print('== field (race-selection.json) ==')
scores = sorted((s for _, s, _ in field if s is not None))
print('agents listed', len(field), '| top raw', max(scores), '| median listed', scores[len(scores) // 2])
for n in sorted(NAMES):
    a = next(a for a in sel if a['agent_name'] == n)
    print(f"{n:8s} race_score {a['race_score']} rank {a['race_rank']} qualifying {a['qualifying_score']}")

print('\n== passed runs per world ==')
print('agent    ' + ' '.join(f'{w:>16s}' for w in worlds) + '      total')
for n in sorted(NAMES):
    row = []
    for w in worlds:
        rs = [r for r in R[n] if r[2] == w]
        row.append(f'{sum(r[3] for r in rs):>3d}/{len(rs):<3d}'.rjust(16))
    print(f'{n:8s} ' + ' '.join(row) + f'   {sum(r[3] for r in R[n])}/{len(R[n])}')

print('\n== passed runs per validator ==')
for n in sorted(NAMES):
    by = collections.defaultdict(list)
    for r in R[n]:
        by[r[0]].append(r[3])
    print(n, {v: f'{sum(x)}/{len(x)}' for v, x in sorted(by.items())})

print('\n== task-paired on shared validators (same validator, same task) ==')
pairs = [('train', 'sasu_v8'), ('train', 'Curlew2'), ('sasu_v8', 'Curlew2')]
for a, b in pairs:
    ka = {(r[0], r[1]): r for r in R[a]}
    kb = {(r[0], r[1]): r for r in R[b]}
    shared = sorted(set(ka) & set(kb))
    if not shared:
        print(a, b, 'no shared validator')
        continue
    vals = sorted({k[0] for k in shared})
    for w in worlds + ['ALL']:
        ks = [k for k in shared if w == 'ALL' or ka[k][2] == w]
        pa = sum(ka[k][3] for k in ks)
        pb = sum(kb[k][3] for k in ks)
        only_a = sum(ka[k][3] and not kb[k][3] for k in ks)
        only_b = sum(kb[k][3] and not ka[k][3] for k in ks)
        print(f'{a} vs {b} validators {vals} {w:16s} n={len(ks):3d} {a}={pa:2d} {b}={pb:2d}'
              f' only_{a}={only_a} only_{b}={only_b}')

print('\n== feedback bodies harvested ==')
for n in sorted(NAMES):
    got = sum(feedback(r[4]) is not None for r in R[n])
    print(n, got, '/', len(R[n]))

print('\n== failure category per world (failed runs with a harvested body) ==')
for w in worlds:
    print('--', w)
    for n in sorted(NAMES):
        c = collections.Counter()
        for r in R[n]:
            if r[2] != w or r[3]:
                continue
            fb = feedback(r[4])
            c[(fb or {}).get('failure_category') or ('<no body>' if fb is None else '<none>')] += 1
        print(f'   {n:8s}', dict(c.most_common()))

print('\n== termination code per world (all runs with a harvested body) ==')
for w in worlds:
    print('--', w)
    for n in sorted(NAMES):
        c = collections.Counter()
        for r in R[n]:
            if r[2] != w:
                continue
            fb = feedback(r[4])
            if fb is None:
                c['<no body>'] += 1
                continue
            c[(fb.get('termination_code'), 'pass' if r[3] else 'fail')] += 1
        print(f'   {n:8s}', dict(sorted(c.items(), key=str)))
