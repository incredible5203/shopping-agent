"""Change B of fork_3 v4 (`_shuns_ok`, used by `Cairn.states_needs` and `_v16_fit`) put to the replica's labelled
listings of the qualifying tasks that carry an exclusion ("Cross off anything with ...").

For each such task: the requirements as v4's own request reading worded them in its judge runs (read from the call
logs), and every listing that real episodes ordered alone, with the replica's label for that order. For each listing,
the code test of every requirement as v3 had it and as v4 has it, run on the fork's own functions with the listing's
record as the store shows it. A listing the code may fill or rescue is one whose every requirement is met.

The fork's file is loaded the way its own fixtures load it (forks/fork_3/analysis/v3-build/guard_fixtures_v3.py,
`load`): a stub proxy client, no network and no model.

usage: python3 -I -B exclusion_on_labels.py AGENT_V4 AGENT_V3 CALL_LOG_ROOT
"""
import collections
import glob
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent_v4, agent_v3, logs = sys.argv[1], sys.argv[2], sys.argv[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402


def load(path):
    sys.argv = [sys.argv[0], path]
    spec = importlib.util.spec_from_file_location('g3_' + Path(path).stem, ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
    g3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g3)
    g3.AGENT = Path(path)
    module, _ = g3.load()
    return module


m4, m3 = load(agent_v4), load(agent_v3)
STORE = RW.Store.get()


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


tasks = {t for t, v in STORE.tasks.items() if 'Cross off anything with' in (v.get('goal_text') or '')}
musts = collections.defaultdict(collections.Counter)
for f in glob.glob(f'{logs}/[ABCD]-*-s0/calls.jsonl'):
    for line in open(f):
        r = json.loads(line)
        task = r['episode'].split(':', 1)[1]
        msgs = (r.get('request') or {}).get('messages') or []
        if task not in tasks or not msgs or not ' '.join(text_of(msgs[0])[:80].split()).startswith('You prepare a shopping task'):
            continue
        content = text_of(((r.get('response') or {}).get('choices') or [{}])[0].get('message') or {})
        at, end = content.find('{'), content.rfind('}')
        try:
            got = json.loads(content[at:end + 1])
        except ValueError:
            continue
        for item in got.get('items') or []:
            musts[task][tuple(str(x) for x in item.get('musts') or [])] += 1


def code_test(m, block, need):
    """The per-requirement test of `states_needs` (the fill at the wrap-up)."""
    prop, _, value = need.partition(':')
    split = lambda text: set(re.sub('[,/;|]', ' ', m._words(text)).split())
    words = split(value)
    plain = any(m._names(m._spelled(prop), m._spelled(k)) and words <= split(str(v)) for k, v in block.items())
    shuns = m._shuns_ok(block, need) if hasattr(m, '_shuns_ok') else None
    return plain or bool(shuns)


print('label of the listing ordered alone (real episodes) against the code test of every requirement, v3 and v4')
summary = collections.Counter()
for task in sorted(tasks):
    reqs = musts[task].most_common(1)[0][0] if musts[task] else ()
    print(f'== {task}: requirements as read {list(reqs)}')
    labels = (STORE.tasks[task].get('labels') or {}).get('orders') or {}
    for key, entry in sorted(labels.items(), key=lambda kv: -(kv[1].get('n') or 0)):
        lines = json.loads(key)
        if len(lines) != 1 or lines[0][1] != 1:
            continue
        pid = lines[0][0]
        record = (STORE.catalogue.get(pid) or {}).get('detail') or {}
        block = m4._fact_block(record) or {}
        v3 = all(code_test(m3, block, need) for need in reqs)
        v4 = all(code_test(m4, block, need) for need in reqs)
        excl = [need for need in reqs if re.match(r'\s*not\s', need.partition(':')[2])]
        shown = {k: v for k, v in block.items() if any(m4._names(m4._spelled(n.partition(':')[0]), m4._spelled(k)) for n in excl)}
        cat = entry.get('category')
        summary[(cat == 'correct', v3, v4)] += 1
        print(f"   {pid} {str(cat):18s} (n {entry.get('n'):3d})  code fill: v3 {'yes' if v3 else 'no ':3s} v4 {'yes' if v4 else 'no ':3s}  fields for the exclusion: {json.dumps(shown)[:120]}")
print('\nlisting label correct / v3 fills / v4 fills: count')
for (ok, v3, v4), n in sorted(summary.items()):
    print(f"   label {'correct' if ok else 'not correct':11s} v3 {'fills' if v3 else 'no':5s} v4 {'fills' if v4 else 'no':5s}: {n}")
