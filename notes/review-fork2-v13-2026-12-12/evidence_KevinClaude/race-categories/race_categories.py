"""Failure categories per agent in races 50 and 51 (public feedback harvests), split by how the run ended.

Run: python3 -I race_categories.py /work/_tensor/oro/harvest
A 'request_not_met' run that placed an order is a wrong item ordered; one that declined is a wrong decline.
"""
import collections
import gzip
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/harvest'
AGENTS = {
    'sasu_v8': '06b18422-cab0-7988-8000-c61201e76116',
    'ORO8': '06b16de2-5f46-7402-8000-354d48be7c26',
    'Star': '06b184bb-62c6-7a2e-8000-c4266457512b',
}
TRAIN = {'race50-2026-12-11': '06b1a93e-1129-7e5d-8000-8f587de472cd',   # train v1 = fork_2 v0
         'race51-2026-12-12': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}   # train v2 = fork_2 v8


def rows(race, aid):
    rd = os.path.join(ROOT, race, 'raw', 'race')
    rid = os.listdir(rd)[0]
    path = os.path.join(rd, rid, aid, 'problems.json.gz')
    body = json.load(gzip.open(path))['body']
    out = []
    for g in body.get('generated_results', []):
        for r in (g.get('items') or {}).get('items', []):
            eid = r['episode_result_id']
            fb = json.load(gzip.open(os.path.join(ROOT, race, 'raw', 'feedback', eid[:2], eid + '.json.gz')))['body']
            out.append((r['validator_hotkey'][:5], r['item_id'], fb.get('failure_category'), fb.get('termination_code')))
    return out


for race, tid in TRAIN.items():
    print('==', race)
    for name, aid in [('train', tid)] + list(AGENTS.items()):
        rs = rows(race, aid)
        cats = collections.Counter(c or 'passed' for _, _, c, _ in rs)
        ordered = sum(1 for _, _, c, t in rs if c == 'request_not_met' and t == 'placed_order')
        declined = sum(1 for _, _, c, t in rs if c == 'request_not_met' and t == 'declined')
        print(f'  {name:8s} n={len(rs)} {dict(sorted(cats.items()))} | request_not_met: ordered {ordered}, declined {declined}')
