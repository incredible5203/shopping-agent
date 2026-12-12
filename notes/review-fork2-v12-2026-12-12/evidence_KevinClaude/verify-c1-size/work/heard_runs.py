import collections, pickle, sys, statistics as stt
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    res = {}
    for a in ('train', 'sasu_v8'):
        per_task = collections.defaultdict(list)
        for r in d['runs']:
            t = r['task']
            if r['agent'] != a or d['shape'][t] <= 1 or not d['held'][t]:
                continue
            got = set()
            for x in r['msgs']:
                if L.cls(x) == 'requirement':
                    got |= x['props'] & d['held'][t]
            per_task[t].append(len(got))
        if per_task:
            runs = [v for vs in per_task.values() for v in vs]
            res[a] = per_task
            print(f'race {race} {a:8s} runs {len(runs)} held-back heard per several-item run {stt.mean(runs):.3f}; task-mean {stt.mean(stt.mean(v) for v in per_task.values()):.3f} over {len(per_task)} tasks')
    if len(res) == 2:
        common = set(res['train']) & set(res['sasu_v8'])
        diffs = [stt.mean(res['train'][t]) - stt.mean(res['sasu_v8'][t]) for t in common]
        print(f'   paired by task ({len(common)}): train - sasu_v8 {stt.mean(diffs):+.3f}; tasks + {sum(x > 0 for x in diffs)} / - {sum(x < 0 for x in diffs)} / 0 {sum(x == 0 for x in diffs)}')
