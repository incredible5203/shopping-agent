"""Pass counts by task shape (my shape; undetermined zero-pass tasks take the evidence's shape for denominators only)."""
import pickle, collections
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/'
E = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
VAL = {'5CAQ': 'Crucible', '5E2L': 'tao.bot(outage)'}
def shape_of(race):
    sh = pickle.load(open(f'{W}shape{race}.pkl', 'rb'))
    ev = pickle.load(open(f'{E}race{race}.pkl', 'rb'))['shape']
    return {t: (v if v else ev.get(t, 0)) for t, v in sh.items()}, sh
for race in (49, 50, 51):
    runs = pickle.load(open(f'{W}mine{race}.pkl', 'rb'))
    sh, raw_sh = shape_of(race)
    # cross-check item verdicts vs feedback 'passed'
    mism = sum((r['verdict'] == 'passed') != r['passed'] for r in runs)
    print(f'== race {race}: runs {len(runs)}, verdict/passed mismatches {mism}; undetermined (zero-pass) tasks {[t for t,v in raw_sh.items() if not v]}')
    agents = sorted({r['agent'] for r in runs})
    for a in ('train', 'sasu_v8', 'Star'):
        rs = [r for r in runs if r['agent'] == a]
        if not rs:
            continue
        one = [r for r in rs if sh[r['task']] <= 1]; sev = [r for r in rs if sh[r['task']] > 1]
        line = f'   {a:8s} all {sum(r["passed"] for r in rs)}/{len(rs)}  one-item {sum(r["passed"] for r in one)}/{len(one)}  several {sum(r["passed"] for r in sev)}/{len(sev)}'
        vals = collections.defaultdict(lambda: [0, 0, 0, 0])
        for r in rs:
            k = vals[r['validator'][:4]]
            if sh[r['task']] <= 1:
                k[0] += r['passed']; k[1] += 1
            else:
                k[2] += r['passed']; k[3] += 1
        line += '  | by validator: ' + '; '.join(f'{v}: one {x[0]}/{x[1]} sev {x[2]}/{x[3]}' for v, x in sorted(vals.items()))
        print(line)
