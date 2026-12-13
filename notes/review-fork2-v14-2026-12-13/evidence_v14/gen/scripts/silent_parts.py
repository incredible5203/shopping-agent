"""Run v13's and v14's own silent_on on one recorded order's final state for one line and an explicit need, and the
per-field _near_holds of the value. Usage (in a replay work dir): python3 -I silent_parts.py RACE TASK LINE 'prop: value' [EID]"""
import sys
sys.dont_write_bytecode = True
import json, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
race, task, line, need = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
eid = sys.argv[5] if len(sys.argv) > 5 else None
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
for e in EPS:
    b = e['body']
    if not b or b['task_id'] != task or b['termination_code'] != 'placed_order' or (eid and e['eid'] != eid):
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None or line not in E.cart_at(calls, k):
        continue
    print('episode', e['eid'], e['agent'], 'passed', b['passed'], 'family', b['family'])
    for name in ('v13', 'v14'):
        V = E.Version(name)
        m = V.m
        ep, _ = V.loom(calls, 60)
        E.feed(ep, calls, k)
        ep.items = [m.Item('x', '', 1, [need])]
        rec = ep.full.get(line) or ep.rows.get(line) or {}
        prop, _, value = need.partition(':')
        value = m._bare_value(value).strip()
        text = ' '.join(str(v) for kk, v in rec.items() if isinstance(v, str))
        blk = m._fact_block(rec) or {}
        print('==', name, 'silent_on ->', ep.silent_on(line, need), '| prop_pairs', ep.prop_pairs(line, prop.strip()), '| bound_pairs', ep.bound_pairs(line, prop.strip(), value),
              '| joined-text _near_holds', m._near_holds(value, text))
        if name == 'v14':
            print('   facts block (from key %s):' % next((kk for kk, vv in rec.items() if isinstance(vv, dict)), None), json.dumps(blk, ensure_ascii=False)[:1500])
            print('   block values holding the value:', [(kk, vv) for kk, vv in blk.items() if m._near_holds(value, str(vv))])
            print('   top-level str fields holding the value (own test):', [kk for kk, vv in rec.items() if isinstance(vv, str) and m._near_holds(value, vv)])
            print('   top-level str fields:', {kk: vv[:160] for kk, vv in rec.items() if isinstance(vv, str)})
    break
