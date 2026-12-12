"""width_within_task.py's comparison without the lowest-scoring agent of each race's single group
(cruz: race 49 0.033, race 50 0.139; Meridian: race 51 0.156)."""
import pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import p1_width as W
for race, drop in ((49, {'cruz'}), (50, {'cruz'}), (51, {'Meridian'})):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    d2 = dict(d); d2['runs'] = [r for r in d['runs'] if r['agent'] not in drop]
    print('--- without', sorted(drop))
    W.report(race, d2, 'run')
