"""The misspelt-key condition (run_typos.py): how each arm named the held-back properties and what it heard.

Reads run folders CELL-ARM-sSEED under the root given. Only episodes that ran whole are read: no model call
refused for the key's limit (status 403) and some spend. For every held-back need of an episode: whether a
question named it by the misspelt key as shown, by its proper name, and whether a reply revealed it.

usage: python3 -I -B typo_report.py RUN_ROOT ARM [ARM ...]
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
STORE = RW.Store.get()
norm = lambda s: ' '.join(re.findall('[a-z0-9]+', str(s).lower()))


def misspelt(field):
    parts = field.split(' ')
    if len(parts) >= 2:
        return ' '.join(parts[:-2] + [parts[-2] + parts[-1]])
    w = parts[0]
    at = next((i for i in range(len(w) // 2, len(w) - 1) if w[i] != w[i + 1]), None)
    return w if at is None else w[:at] + w[at + 1] + w[at] + w[at + 2:]


tally = collections.defaultdict(collections.Counter)
by_field = collections.defaultdict(collections.Counter)
lines = collections.defaultdict(list)
runs = collections.Counter()
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/calls.jsonl') or not os.path.exists(run + '/episodes.jsonl'):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if arm not in arms:
        continue
    runs[arm] += 1
    refused = {json.loads(l).get('episode') for l in open(run + '/calls.jsonl') if json.loads(l).get('status') in (402, 403)}
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        tally[arm]['episodes started'] += 1
        if ep['episode'] in refused or not (ep.get('cost_usd') or 0):
            continue
        task = ep['task']
        w = json.load(open(f"{run}/worlds/{ep['slot']}-{task}.json"))
        trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
        tally[arm]['whole episodes'] += 1
        tally[arm]['passed'] += bool(ep['verdict'].get('correct'))
        tally[arm]['keys said in another spelling (trace respelt)'] += sum(1 for e in trace if e.get('kind') == 'respelt')
        tally[arm]['labels left out of the lane (trace plan_unlisted)'] += sum(len(e.get('labels') or []) for e in trace if e.get('kind') == 'plan_unlisted')
        for need in STORE.tasks[task].get('hidden_needs') or []:
            field, typo = need['field'], misspelt(need['field'])
            texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
            value = str(need.get('value') or '').lower()
            heard = any(r in texts or (value and value in str(r).lower()) for r in w.get('replies') or [])
            raw = right = False
            for q in w.get('messages') or []:
                props = [norm(p) for p in RW.listed_properties(q)]
                raw |= norm(typo) in props
                right |= norm(field) in props
            t = tally[arm]
            t['needs'] += 1
            t['heard'] += heard
            t['named by the misspelt key'] += raw
            t['named by the proper name'] += right
            t['named by both'] += raw and right
            t['named by the proper name and heard'] += right and heard
            t['named by the misspelt key only and heard'] += raw and (not right) and heard
            by_field[arm][(field, 'needs')] += 1
            by_field[arm][(field, 'proper name')] += right
            by_field[arm][(field, 'heard')] += heard
            lines[arm].append(f"{cell} {seed} {task} {field!r} shown as {typo!r}: misspelt {raw}, proper {right}, heard {heard} | " + ' | '.join(' / '.join(RW.listed_properties(q)) for q in w.get('messages') or []))
for arm in arms:
    t = tally[arm]
    print(f"=== {arm}: runs {runs[arm]}; episodes started {t['episodes started']}; whole episodes {t['whole episodes']}; passed {t['passed']} ===")
    if not t['needs']:
        continue
    print(f"   held-back needs {t['needs']}: named by the misspelt key {t['named by the misspelt key']}, by the proper name {t['named by the proper name']} (both {t['named by both']}); "
          f"heard {t['heard']} ({t['heard'] / t['needs']:.0%}); heard of those named by the proper name {t['named by the proper name and heard']} of {t['named by the proper name']}; "
          f"heard of those named by the misspelt key only {t['named by the misspelt key only and heard']} of {t['named by the misspelt key'] - t['named by both']}")
    print(f"   traces: respelt {t['keys said in another spelling (trace respelt)']}, plan_unlisted labels {t['labels left out of the lane (trace plan_unlisted)']}")
    fields = sorted({f for f, _ in by_field[arm]})
    print('   by property: ' + '; '.join(f"{f}: proper name {by_field[arm][(f, 'proper name')]} of {by_field[arm][(f, 'needs')]}, heard {by_field[arm][(f, 'heard')]}" for f in fields))
    for l in lines[arm]:
        print('      ' + l[:300])
