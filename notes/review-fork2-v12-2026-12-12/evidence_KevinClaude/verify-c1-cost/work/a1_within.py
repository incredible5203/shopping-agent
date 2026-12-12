import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *
for race in (49, 50, 51):
    D = load(race)
    nsev = sum(1 for t in D['shape'] if D['shape'][t] > 1)
    print(f'== race {race}: tasks {len(D["shape"])}, several-item {nsev}, shape ties across 1/>1: {D["ties"]}')
    rows = within(D)
    print(fmt(summarize(D, rows, 'all'), 'full field'))
    drop = {49: {'cruz'}, 50: {'cruz'}, 51: {'Meridian'}}[race]
    rows2 = within(D, drop=drop)
    print(fmt(summarize(D, rows2, 'drop'), f'without {sorted(drop)}'))
