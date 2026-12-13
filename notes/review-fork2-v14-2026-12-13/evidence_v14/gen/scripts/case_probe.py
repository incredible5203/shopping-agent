"""Rebuild one recorded order's final checkout state with the agent's own path and print, for one line and need,
the stored record, the fact block, silent_on's parts for v13 and v14, and per-field _near_holds results.
Usage (in a replay work dir): python3 -I case_probe.py RACE TASK LINE NEED_SUBSTRING [EID]"""
import sys
sys.dont_write_bytecode = True
import collections, json, pickle, re
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
race, task, line, sub = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
eid = sys.argv[5] if len(sys.argv) > 5 else None
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
V13, V14 = E.Version('v13'), E.Version('v14')
for e in EPS:
    b = e['body']
    if not b or b['task_id'] != task or b['termination_code'] != 'placed_order' or (eid and e['eid'] != eid):
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None or line not in E.cart_at(calls, k):
        continue
    print('episode', e['eid'], e['agent'], 'passed', b['passed'], 'family', b['family'])
    for V in (V13, V14):
        ep, _ = V.loom(calls, 60)
        E.feed(ep, calls, k)
        rec = ep.full.get(line) or ep.rows.get(line) or {}
        m = V.m
        print('==', V.name, 'in full', line in ep.full)
        if V is V14:
            print('stored record:', json.dumps({kk: (vv[:400] if isinstance(vv, str) else vv) for kk, vv in rec.items()}, ensure_ascii=False)[:3000])
        # needs from the shopper replies of this run that contain the substring
        needs = [r for r in {c['reply'] for c in calls[:k] if c['reply']} if sub.lower() in r.lower()]
        print('replies with', repr(sub), needs[:3])
    break
