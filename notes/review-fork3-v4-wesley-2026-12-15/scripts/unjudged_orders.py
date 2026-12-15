"""The one-item orders the replica could not judge, for one arm: for each, the requirements the arm's own request
reading wrote in that episode, and the ordered listing's fields named for them (the replica catalogue's record, as the
fork's `_fact_block` reads it, matched with the fork's `_names` and `_spelled`).

The fork's file is loaded the way its own fixtures load it (forks/fork_3/analysis/v3-build/guard_fixtures_v3.py,
`load`): a stub proxy client, no network and no model.

usage: python3 -I -B unjudged_orders.py AGENT ROOT ARM      (ROOT holds CELL-ARM-s0 run folders, cells A-D)
"""
import glob
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent, root, arm = sys.argv[1], sys.argv[2], sys.argv[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

sys.argv = [sys.argv[0], agent]
spec = importlib.util.spec_from_file_location('g3', ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
g3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g3)
g3.AGENT = Path(agent)
m, _ = g3.load()
STORE = RW.Store.get()
HEAD = 'You prepare a shopping task'


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


for run in sorted(glob.glob(os.path.join(root, f'[ABCD]-{arm}-s0'))):
    readings = {}
    for line in open(os.path.join(run, 'calls.jsonl')):
        if HEAD not in line:
            continue
        r = json.loads(line)
        msgs = (r.get('request') or {}).get('messages') or []
        if not msgs or not ' '.join(text_of(msgs[0])[:80].split()).startswith(HEAD):
            continue
        out = text_of(((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {})
        try:
            got = json.loads(out[out.find('{'):out.rfind('}') + 1])
        except ValueError:
            continue
        readings[r['episode']] = [str(n) for item in got.get('items') or [] for n in item.get('musts') or []]
    for line in open(os.path.join(run, 'episodes.jsonl')):
        e = json.loads(line)
        if (e.get('verdict') or {}).get('category') != 'unjudged':
            continue
        detail = ' '.join((e.get('verdict') or {}).get('details') or [])
        order = json.loads(detail.split('judges this order: ', 1)[1].split(' fallback', 1)[0].rstrip('", ')) if 'judges this order: ' in detail else []
        musts = readings.get(e.get('episode'), [])
        print(f"{os.path.basename(run)} {e.get('task')}: requirements as read {musts}")
        for pid, qty in order:
            block = m._fact_block((STORE.catalogue.get(pid) or {}).get('detail') or {}) or {}
            named = {k: v for k, v in block.items() if any(m._names(m._spelled(n.partition(':')[0]), m._spelled(k)) for n in musts)}
            print(f'   ordered {pid} x{qty}: fields named for the requirements {json.dumps(named)[:200]}')
