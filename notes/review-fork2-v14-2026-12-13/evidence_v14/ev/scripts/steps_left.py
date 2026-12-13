"""Steps left at the final successful checkout, as field_silent.py computes it (task max step_count - (step - 1)),
per race, for the fork_2 race agent ('train') and the field; share at or above silent_hold's threshold
(left >= tail() + value_room = 13 or 14, agent.py:12951, 1712, 2110-2112). Also the field-wide passing orders of
t-bea985d140 (race 50). Run in a replay work directory: python3 -I steps_left.py RACE"""
import sys
sys.dont_write_bytecode = True
import collections, os, pickle, statistics
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
race = int(sys.argv[1])
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
MAXS = collections.defaultdict(int)
for e in EPS:
    if e['body']:
        MAXS[e['body']['task_id']] = max(MAXS[e['body']['task_id']], e['body']['step_count'])
rows = collections.defaultdict(list)
for e in EPS:
    b = e['body']
    if not b or b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        continue
    left = MAXS[b['task_id']] - (calls[k]['step'] - 1)
    rows['field'].append((left, b['passed'], b['task_id']))
    if e['agent'] == 'train':
        rows['train'].append((left, b['passed'], b['task_id']))
print(f'race {race}: agents {sorted({e["agent"] for e in EPS if e["agent"] in ("train", "sasu_v8")})}, train aid {sorted({e["aid"] for e in EPS if e["agent"] == "train"})}')
for who in ('field', 'train'):
    r = rows[who]
    if not r:
        print(' ', who, 'none'); continue
    ls = [x[0] for x in r]
    ge14 = sum(x >= 14 for x in ls); ge20 = sum(x >= 20 for x in ls)
    print(f'  {who}: placed orders {len(r)}, steps left median {statistics.median(ls)}, mean {statistics.mean(ls):.1f}, '
          f'>=14 (silent_hold can fire) {ge14} ({ge14/len(r):.0%}), >=20 {ge20} ({ge20/len(r):.0%})')
