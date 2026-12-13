"""Where F1 changes silent_on in the race replay (20 steps left): for every placed order, every cart line and heard
need, compare v13's silent_on predicate with v14's (both evaluated on v14's built episode, agent.py:12938-12947) and
print the fact key/value that F1's value-only test matched. Shows whether the matched key is related to the property.
Run in a replay work directory: python3 -I f1_matches.py RACE"""
import sys
sys.dont_write_bytecode = True
import collections, importlib.util
RACE = sys.argv[1]
V14 = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
sys.argv = ['field_silent.py', RACE, 'v14', f'v14={V14}']
spec = importlib.util.spec_from_file_location('fs', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/v14-candidates/field_silent.py')
fs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fs)
E = fs.E
fs.V = E.Version('v14')
m = fs.V.m
hits = collections.Counter()
rows = []
for e in fs.EPS:
    b = e['body']
    if not b or b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        continue
    cart = E.cart_at(calls, k)
    if not cart:
        continue
    try:
        ep, store, items = fs.build(calls, k, cart, b['task_id'], 20)
    except Exception as exc:
        hits['build error'] += 1
        continue
    owned = ep.line_items()
    for line in ep.cart_ids():
        number = owned.get(line, 0)
        if not number:
            continue
        for owner, need in ep.needs_now():
            if owner != number or ':' not in need:
                continue
            prop, _, value = need.partition(':')
            value = m._bare_value(value).strip()
            if not value or ep.prop_pairs(line, prop.strip()) or ep.bound_pairs(line, prop.strip(), value):
                continue
            record = ep.full.get(line) or ep.rows.get(line) or {}
            text = ' '.join(str(v) for kk, v in record.items() if isinstance(v, str))
            if m._near_holds(value, text):
                continue
            facts = m._fact_block(record) or {}
            matched = [(fk, fv) for fk, fv in facts.items() if m._near_holds(value, str(fv))]
            if matched:
                held = ep.need_holds(line, need, True)
                hits['v13 silent, v14 not'] += 1
                rows.append((b['task_id'], e['agent'], e['run'], b['passed'], line, need, matched[:3], 'need_holds' if held else ''))
print(f'race {RACE}:', dict(hits))
seen = set()
for r in sorted(rows, key=str):
    sig = (r[0], r[4], r[5], str(r[6]))
    if sig in seen:
        continue
    seen.add(sig)
    n = sum(1 for x in rows if (x[0], x[4], x[5], str(x[6])) == sig)
    print(f"  {r[0]} line {r[4]} need {r[5]!r} matched {r[6]} {r[7]} | orders {n}, passed {sum(1 for x in rows if (x[0], x[4], x[5], str(x[6])) == sig and x[3])}")
