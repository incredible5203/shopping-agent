"""What kinds of store calls a run makes, per world and agent: searches, price-capped searches, page opens, cart
writes, messages, and how the capped searches are used (their number, whether the caps fall, the step of the first).

A search tool of a world is a tool some call of which returned three or more listing ids without naming one in its
arguments. A price-capped search is a call to such a tool with a numeric argument of 50 or more whose key is not a
paging key (page, start, offset, skip, marker, token, cursor, index, from), as in the v17 review's price_cap_use.py.
An open is a non-cart call whose arguments name a listing.

usage: python3 -I -B calls_by_world.py AGENT[,AGENT...] RACE=RAW[,RAW...] [RACE=RAW...]
"""
import collections
import gzip
import json
import os
import re
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readers  # noqa: E402,F401  (one more cart-write form)
import g1_race_measures as G  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
PAGING = re.compile(r'page|start|offset|skip|marker|token|cursor|index|from', re.I)
agents = sys.argv[1].split(',')
pct = lambda a, b: f'{100 * a / b:3.0f}%' if b else '  - '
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
    search = collections.defaultdict(set)
    capkeys = collections.defaultdict(collections.Counter)
    for _, b in bodies:
        for step in b.get('interaction') or []:
            for call in step.get('calls') or []:
                if len(set(PID.findall(json.dumps(call.get('observation'))))) >= 3 and not PID.search(json.dumps(call.get('args') or {})):
                    search[b.get('family')].add(call.get('tool_name'))
    rows = collections.defaultdict(list)
    for name, b in bodies:
        if name not in agents:
            continue
        w = b.get('family')
        n_search = n_cap = n_open = n_cart = n_msg = n_empty = 0
        caps, first_cap = [], None
        steps = b.get('interaction') or []
        for si, step in enumerate(steps):
            if step.get('shopper_message'):
                n_msg += 1
            for call in step.get('calls') or []:
                args = call.get('args') or {}
                if G.cart_of(call) is not None:
                    n_cart += 1
                    continue
                if call.get('tool_name') in search[w] and not PID.search(json.dumps(args)):
                    n_search += 1
                    found = len(set(PID.findall(json.dumps(call.get('observation')))))
                    n_empty += found == 0
                    keys = [(k, v) for k, v in args.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 50 and not PAGING.search(k)]
                    if keys:
                        n_cap += 1
                        caps.append(keys[0][1])
                        first_cap = si + 1 if first_cap is None else first_cap
                        capkeys[w][(call.get('tool_name'), keys[0][0])] += 1
                elif PID.search(json.dumps(args)):
                    n_open += 1
        falls = sum(1 for i in range(1, len(caps)) if caps[i] < caps[i - 1])
        rows[(w, name)].append(dict(passed=bool(b.get('passed')), steps=len(steps), search=n_search, cap=n_cap, open=n_open, cart=n_cart, msg=n_msg,
                                    empty=n_empty, falls=falls, first_cap=first_cap, term=b.get('termination_code'), cat=b.get('failure_category')))
    print(f'################ race {race}')
    for w in sorted(search):
        print(f"   {w[:8]}: search tools {sorted(search[w])}; keys read as a price cap {dict(capkeys[w].most_common(3))}")
    print(f"   {'world':9s} {'agent':10s} runs  steps  searches (empty)  capped searches: runs with one / per run / falling caps per run / first at step   opens  cart writes  msgs   pass with a capped search / without")
    for (w, name), rs in sorted(rows.items()):
        withc = [r for r in rs if r['cap']]
        without = [r for r in rs if not r['cap']]
        fc = [r['first_cap'] for r in withc]
        print(f"   {w[:8]:9s} {name:10s} {len(rs):3d}  {statistics.mean(r['steps'] for r in rs):5.1f}  {statistics.mean(r['search'] for r in rs):5.1f} ({statistics.mean(r['empty'] for r in rs):4.1f})        "
              f"{pct(len(withc), len(rs))} / {statistics.mean(r['cap'] for r in rs):4.1f} / {statistics.mean(r['falls'] for r in rs):4.1f} / {statistics.median(fc) if fc else 0:4.0f}                                 "
              f"{statistics.mean(r['open'] for r in rs):5.1f}  {statistics.mean(r['cart'] for r in rs):4.1f}       {statistics.mean(r['msg'] for r in rs):4.2f}   {pct(sum(r['passed'] for r in withc), len(withc))} of {len(withc):2d} / {pct(sum(r['passed'] for r in without), len(without))} of {len(without):2d}")
