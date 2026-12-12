# Task-level paired bootstrap for (train - sasu_v8) under the v12 schedule, and for C1's gain (v12 - v8) per lane set.
import sys, pickle, random
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'


def mean(v):
    return sum(v) / len(v)


for name, model in (('r51', 'r51'), ('r50', 'r50'), ('r50', 'r51')):
    res = pickle.load(open(f'{W}/main_{name}_{model}.pkl', 'rb'))
    tasks = sorted(set.intersection(*[set(v) for v in res.values()]))
    per = lambda key: {t: mean(res[key][t]) for t in tasks}
    print(f'== {name} lanes, reply model {model}: tasks {len(tasks)}')
    rng = random.Random(7)
    idx = [[rng.randrange(len(tasks)) for _ in tasks] for _ in range(4000)]
    for variant in ('U as N', 'U half source', 'U source', 'U own', 'symmetric lane0'):
        tr12, sa12 = per(('train', variant, 'v12')), per(('sasu_v8', variant, 'v12'))
        tr8, sa8 = per(('train', variant, 'v8')), per(('sasu_v8', variant, 'v8'))
        d = [tr12[t] - sa12[t] for t in tasks]
        gt = [tr12[t] - tr8[t] for t in tasks]
        gs = [sa12[t] - sa8[t] for t in tasks]
        out = []
        for lab, v in (('train-sasu (v12 sched)', d), ('C1 gain on train lanes', gt), ('C1 gain on sasu lanes', gs)):
            bs = sorted(mean([v[i] for i in ix]) for ix in idx)
            hi = sum(1 for x in v if x > 1e-9); lo = sum(1 for x in v if x < -1e-9)
            out.append(f'{lab} {mean(v):+.3f} [{bs[100]:+.3f},{bs[3899]:+.3f}] tasks +{hi}/-{lo}')
        print(f'   {variant:16s} ' + ' | '.join(out))
