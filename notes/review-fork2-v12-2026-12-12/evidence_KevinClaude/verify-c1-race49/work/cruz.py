import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work')
import verify as V
for race in (49, 50, 51):
    runs, by, shape, held = V.prep(race)
    ag = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in runs:
        a = ag[r['agent']]
        a[0] += 1; a[1] += r['passed']; a[2] += len(r['seq']); a[3] += sum(1 for x in r['seq'] if x[0]); a[4] += sum(1 for x in r['seq'] if x[0] == 1)
    if 'cruz' not in ag:
        print(race, 'no cruz'); continue
    tot = sorted(((v[1] / v[0], k) for k, v in ag.items()), reverse=True)
    rank = [k for _, k in tot].index('cruz') + 1
    c = ag['cruz']
    print(f'race {race}: cruz runs {c[0]} passed {c[1]} ({c[1]/c[0]:.1%}), rank {rank}/{len(ag)}; msgs/run {c[2]/c[0]:.2f}; property questions/run {c[3]/c[0]:.2f}; single share {c[4]/max(c[3],1):.0%}')
    print('   field pass rates: ' + ', '.join(f'{k} {p:.0%}' for p, k in tot))
    ex = [r for r in runs if r['agent'] == 'cruz' and shape[r['task']] > 1][:2]
    for r in ex:
        print('   example', r['task'], 'passed', r['passed'])
        for w, kind, props, m, reply in r['seq']:
            print(f'      [w={w} {kind}] {m[:120]!r}')
