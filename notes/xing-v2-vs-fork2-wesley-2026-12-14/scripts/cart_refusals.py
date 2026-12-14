"""Cart writes the store did not accept, per world and agent, and what the run did next.

A cart tool of a world is a tool some call of which is read as a cart write (fork_2's role-free reader with the one
more form of readers.py). A call to such a tool that names a listing and is not read as a cart write is a write the
store did not accept as sent (a refusal, an error, a sold-out reply): its reply is shown by kind. For each such
call: whether the run later placed an order, and whether it passed.

usage: python3 -I -B cart_refusals.py AGENT[,AGENT...] RACE=RAW[,RAW...] [RACE=RAW...]
"""
import collections
import gzip
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readers  # noqa: E402,F401
import g1_race_measures as G  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
agents = sys.argv[1].split(',')
for spec in sys.argv[2:]:
    race, raws = spec.split('=', 1)
    bodies = []
    for raw in raws.split(','):
        for a in json.load(open(raw + '/race-selection.json'))['agents']:
            p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
            if not os.path.exists(p):
                continue
            for g in json.load(gzip.open(p))['body'].get('generated_results') or []:
                for it in g['items']['items']:
                    e = it.get('episode_result_id')
                    f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                    if e and os.path.exists(f):
                        bodies.append((a['agent_name'], json.load(gzip.open(f))['body']))
    cart_tools = collections.defaultdict(set)
    for _, b in bodies:
        for step in b.get('interaction') or []:
            for call in step.get('calls') or []:
                if G.cart_of(call) is not None:
                    cart_tools[b.get('family')].add(call.get('tool_name'))
    print(f'################ race {race}; cart tools per world: ' + '; '.join(f'{w[:8]} {sorted(t)}' for w, t in sorted(cart_tools.items())))
    kinds = collections.defaultdict(collections.Counter)
    per = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    for name, b in bodies:
        w = b.get('family')
        writes = bad = 0
        for step in b.get('interaction') or []:
            for call in step.get('calls') or []:
                if call.get('tool_name') not in cart_tools[w] or not PID.search(json.dumps(call.get('args') or {})):
                    continue
                writes += 1
                if G.cart_of(call) is None:
                    bad += 1
                    obs = call.get('observation')
                    text = json.dumps(obs)
                    text = PID.sub('P', re.sub(r'\d+', 'N', text))[:110]
                    kinds[w][text] += 1
        if name in agents:
            c = per[(w, name)]
            c[0] += 1
            c[1] += writes
            c[2] += bad
            c[3] += bool(bad)
            c[4] += bool(bad) and b.get('termination_code') == 'placed_order'
            c[5] += bool(bad) and bool(b.get('passed'))
    for w in sorted(kinds):
        print(f'   {w[:8]}: replies to cart writes not read as accepted, all harvested agents (most frequent):')
        for text, n in kinds[w].most_common(5):
            print(f'        {n:5d}  {text}')
    print(f"   {'world':9s} {'agent':10s} runs  cart writes  not accepted  runs with one  of those: ordered / passed")
    for (w, name), c in sorted(per.items()):
        print(f'   {w[:8]:9s} {name:10s} {c[0]:3d}   {c[1]:5d}        {c[2]:5d}          {c[3]:3d}          {c[4]:3d} / {c[5]:3d}')
