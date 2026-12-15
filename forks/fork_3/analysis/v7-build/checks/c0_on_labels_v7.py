"""(v7 build copy of Wesley's notes/review-fork3-v6-wesley-2026-12-15/scripts/c0_on_labels.py: the test is the candidate's own
C0 per-listing test, `c0_hit` below, in place of v6's exclusion and limit test written out.)

fork_3 v6's final purchase check (C0, `Cairn.buy_faults`), its requirement test alone, on the replica's labelled
orders: would it block an order the replica labels correct?

C0 faults a held listing when, for a requirement of its (single) item, `_shuns_ok(block, need, True)` is False (an
excluded value held exactly) or `_v16_limit_state(block, need)` is 'broken' (a number in a field named for the property
breaks the requirement's limit or equality). C0 then tries one repair and otherwise does not buy.

For every one-item task of the replica, the requirements are those v6's own request reading wrote in its judge runs
(the call logs of the given run root, cells A-D; the most common reading per task). Every listing that real episodes
ordered alone is tested with v6's own functions, loaded through the fork's fixture loader
(forks/fork_3/analysis/v3-build/guard_fixtures_v3.py, `load`; a stub client, no network, no model).

Printed: per label (correct, not correct), the listings C0's requirement test would block, with the requirement and
the listing's fields named for it.

usage: python3 -I -B c0_on_labels.py AGENT_V6 RUN_ROOT
"""
import collections
import glob
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent, logs = sys.argv[1], sys.argv[2]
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


def c0_hit(block, need):
    """C0's per-listing requirement test as the candidate defines it: the exclusion test (hard), the limit test
    (`_c0_broken` where defined, else v6's `_v16_limit_state(...) == 'broken'`) and the plain contradiction (`_c0_clash`,
    scope C, where defined)."""
    if m._shuns_ok(block, need, True) is False:
        return True
    if (m._c0_broken(block, need) if hasattr(m, '_c0_broken') else m._v16_limit_state(block, need) == 'broken'):
        return True
    return hasattr(m, '_c0_clash') and bool(m._c0_clash(block, need))
HEAD = 'You prepare a shopping task'


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


readings = collections.defaultdict(collections.Counter)
for f in glob.glob(f'{logs}/[ABCD]-*-s*/calls.jsonl'):
    for line in open(f):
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
        items = got.get('items') or []
        if len(items) == 1:
            readings[r['episode'].split(':', 1)[1]][tuple(str(x) for x in items[0].get('musts') or [])] += 1

tally = collections.Counter()
blocked = []
for task, counter in sorted(readings.items()):
    musts = counter.most_common(1)[0][0]
    labels = ((STORE.tasks.get(task) or {}).get('labels') or {}).get('orders') or {}
    for key, entry in labels.items():
        lines = json.loads(key)
        if len(lines) != 1 or lines[0][1] != 1:
            continue
        pid = lines[0][0]
        block = m._fact_block((STORE.catalogue.get(pid) or {}).get('detail') or {}) or {}
        label = 'correct' if entry.get('category') == 'correct' else 'not correct'
        tally[(label, 'listings')] += 1
        if not block:
            continue
        hits = [need for need in musts if c0_hit(block, need)]
        if hits:
            tally[(label, 'blocked')] += 1
            fields = {k: v for k, v in block.items() for need in hits if m._names(m._spelled(need.partition(':')[0]), m._spelled(k))}
            blocked.append((label, task, pid, entry.get('n'), hits, json.dumps(fields)[:160]))
print(f'{agent}: C0 requirement test on the replica\'s labelled one-item orders; requirements from {logs}')
print(f'   tasks read: {len(readings)}')
for label in ('correct', 'not correct'):
    print(f"   label {label:11s}: {tally[(label, 'listings')]:4d} listings; C0 would block {tally[(label, 'blocked')]}")
for label, task, pid, n, hits, fields in blocked:
    print(f'      [{label}] {task} {pid} (ordered {n} times): {hits} | {fields}')
