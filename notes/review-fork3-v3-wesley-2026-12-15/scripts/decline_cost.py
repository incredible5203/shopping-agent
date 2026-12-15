"""What declines and validator stops cost in one race, estimated by the other harvested agents' pass rate on the
same task; and how runs on tasks of four items or more ended (passed, declined with how many steps left, stopped).

usage: python3 -I -B decline_cost.py CACHE RACE AGENT[,AGENT...]
"""
import collections
import pickle
import statistics
import sys

cache, race, agents = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(',')
runs = [r for r in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb')) if r['race'] == race]
by_task = collections.defaultdict(list)
for r in runs:
    by_task[r['task']].append(r)


def others_rate(r):
    g = [x for x in by_task[r['task']] if x['agent'] != r['agent']]
    return sum(x['passed'] for x in g) / len(g) if g else 0.0


print(f'race {race}: {len({r["agent"] for r in runs})} agents harvested')
print('   agent      failed declines (cost)   stopped by the validator (cost)   [cost: passes at the other agents\' rate on the same tasks]')
for a in agents:
    g = [r for r in runs if r['agent'] == a]
    d = [r for r in g if r['term'] == 'declined' and not r['passed']]
    s = [r for r in g if r['term'] == 'no_final_order']
    print(f"   {a:10s} {len(d):4d} ({sum(others_rate(r) for r in d):4.1f})                {len(s):4d} ({sum(others_rate(r) for r in s):4.1f})")
print('\n   tasks of four items or more: runs, passed, declined, steps left at a decline (median), stopped;'
      ' then the cost of the failed declines and of the stops on these tasks alone')
for a in agents:
    g = [r for r in runs if r['agent'] == a and r['items'] >= 4]
    d = [r for r in g if r['term'] == 'declined']
    left = [r['limit'] - r['steps'] for r in d]
    fd = [r for r in d if not r['passed']]
    st = [r for r in g if r['term'] == 'no_final_order']
    print(f"   {a:10s} {len(g):4d} {sum(r['passed'] for r in g):4d} {len(d):4d} {statistics.median(left) if left else '-':>6} {len(st):4d}"
          f"   declines {len(fd):3d} ({sum(others_rate(r) for r in fd):4.1f})  stops {len(st):3d} ({sum(others_rate(r) for r in st):4.1f})")
