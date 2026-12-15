"""The smoke of one version beside the smoke of the version before it, episode by episode.

For the v19 review. v19 differs from v18 in two places only: the state for a loop call the spend guard refuses
(trace kind starved) and the reading of a heavy cart-judge reply that could not be read (a check.judges row of the
heavy model marked unread in the trace's calls record, after a light pre-check that said "not right"). So a
difference between two smokes is the repairs' doing only where one of those two marks is in the newer trace.

Reads two pairs of run folders (the 30 one-item tasks; the six four-goal baskets). For every goal: the verdict in
each run; for every episode: where the two traces first part (the index and kind of the first event that differs,
the clock left out), and the two marks in the newer trace. Nothing is run and nothing is written.

usage: python3 -I -B smoke_paths.py OLD_REPLICA NEW_REPLICA OLD_BASKET NEW_BASKET
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
old_replica, new_replica, old_basket, new_basket = sys.argv[1:5]


def episodes(run):
    out = {}
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        path = f"{run}/events/{ep['slot']}-{ep['task']}.json"
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)] if os.path.exists(path) else []
        out[ep['task']] = (ep, trace)
    return out


def goals(ep):
    verdict = ep.get('verdict') or {}
    parts = [p for d in verdict.get('details') or [] if isinstance(d, dict) for p in d.get('parts') or []]
    if parts:
        return {p['task']: p.get('category') for p in parts}
    return {ep['task']: verdict.get('category')}


def parting(a, b):
    a = [{k: v for k, v in e.items() if k != 'at'} for e in a if e.get('kind') != 'calls']
    b = [{k: v for k, v in e.items() if k != 'at'} for e in b if e.get('kind') != 'calls']
    for index, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return index, x.get('kind'), y.get('kind')
    return (min(len(a), len(b)), 'end', 'end') if len(a) != len(b) else (None, None, None)


def marks(trace):
    rows = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
    starved = sum(1 for e in trace if e.get('kind') == 'starved')
    unread = collections.Counter((r.get('call'), str(r.get('model')).split('/')[-1]) for r in rows if r.get('unread'))
    heavy_unread = sum(n for (call, model), n in unread.items() if call == 'check.judges' and 'sonnet' in model)
    checks = sum(1 for r in rows if r.get('call') in ('check', 'check.judges'))
    return starved, heavy_unread, dict(unread), checks


for title, old, new in (('the 30 one-item tasks', old_replica, new_replica), ('the six four-goal baskets', old_basket, new_basket)):
    a, b = episodes(old), episodes(new)
    assert sorted(a) == sorted(b), 'the two runs hold different tasks'
    ga = {g: c for ep, _ in a.values() for g, c in goals(ep).items()}
    gb = {g: c for ep, _ in b.values() for g, c in goals(ep).items()}
    lost = sorted(g for g in ga if ga[g] == 'correct' and gb.get(g) != 'correct')
    gained = sorted(g for g in gb if gb[g] == 'correct' and ga.get(g) != 'correct')
    print(f'===== {title}: {os.path.basename(old)} -> {os.path.basename(new)}')
    print(f"   goals correct {sum(c == 'correct' for c in ga.values())} of {len(ga)} -> {sum(c == 'correct' for c in gb.values())} of {len(gb)}; "
          f'lost {len(lost)}: {[(g, ga[g], gb[g]) for g in lost]}; gained {len(gained)}: {[(g, ga[g], gb[g]) for g in gained]}')
    first = collections.Counter()
    starved_all = heavy_unread_all = checks_all = same_all = 0
    unread_all = collections.Counter()
    for task in sorted(a):
        index, ka, kb = parting(a[task][1], b[task][1])
        starved, heavy_unread, unread, checks = marks(b[task][1])
        starved_all += starved
        heavy_unread_all += heavy_unread
        checks_all += checks
        unread_all.update(unread)
        same_all += index is None
        first['no event differs' if index is None else f'event {index} ({ka})' if ka == kb else f'event {index} ({ka} / {kb})'] += 1
        holds = [g for g in lost if g in task]
        if holds:
            print(f'   lost {holds}: the traces first part at event {index} ({ka} / {kb}); in the newer trace: starved entries {starved}, '
                  f'unread heavy check.judges rows {heavy_unread}, cart-judge calls {checks}')
    print(f'   episodes {len(a)}: with the same events throughout {same_all}; where the others first part: {dict(sorted(first.items(), key=lambda kv: -kv[1]))}')
    print(f'   the newer run in all: starved entries {starved_all}; unread heavy check.judges rows {heavy_unread_all}; cart-judge calls {checks_all}; '
          f'rows marked unread, by call and model: {dict(unread_all) or "none"}')
