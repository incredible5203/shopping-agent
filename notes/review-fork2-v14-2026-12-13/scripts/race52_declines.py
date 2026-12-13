"""Race-52 declines of train, sasu_v8 and Curlew2: how many fell on tasks the field shows can be passed.

A task is passable when some run of any listed agent passed it (problems.json verdicts). A wrong decline is a decline
on a passable task. Split by world and by the agent's validator.

usage: python3 -I race52_declines.py <harvest raw2 dir>
"""
import collections
import glob
import gzip
import json
import os
import sys

ROOT = sys.argv[1]
NAMES = ['train', 'sasu_v8', 'Curlew2']
sel = json.load(open(os.path.join(ROOT, 'race-selection.json')))['agents']


def items(aid):
    p = glob.glob(os.path.join(ROOT, 'race', '*', aid, 'problems.json.gz'))[0]
    for g in json.load(gzip.open(p))['body']['generated_results']:
        for it in g['items']['items']:
            yield it


passed_by = collections.Counter()
for a in sel:
    for it in items(a['agent_version_id']):
        passed_by[it['item_id']] += it['verdict_status'] == 'passed'
print('listed agents', len(sel), '| tasks passed by some run', sum(v > 0 for v in passed_by.values()), 'of', len(passed_by))

for n in NAMES:
    aid = next(a['agent_version_id'] for a in sel if a['agent_name'] == n)
    c = collections.Counter()
    for it in items(aid):
        e = it['episode_result_id']
        f = os.path.join(ROOT, 'feedback', e[:2], e + '.json.gz')
        if not os.path.exists(f):
            c['no body'] += 1
            continue
        b = json.load(gzip.open(f))['body']
        if b.get('termination_code') != 'declined':
            continue
        c[('declined', it['family'][:6])] += 1
        if passed_by[it['item_id']] > 0:
            c[('wrong decline', it['family'][:6])] += 1
            c['wrong decline'] += 1
        c['declined'] += 1
    print(n, dict(sorted(c.items(), key=str)))
