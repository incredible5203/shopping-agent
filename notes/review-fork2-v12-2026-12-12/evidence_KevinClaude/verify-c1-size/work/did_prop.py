"""Task-level train - sasu_v8 difference in the share of held-back properties heard (property level, the evidence
pickles' held sets and reply props with the hand labels), several-item vs one-item tasks; my own aggregation."""
import collections, pickle, sys, random, statistics as stt
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
random.seed(11)
for race in (50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    for vfilter in ('all', 'shared'):
        share = collections.defaultdict(list); cnt = collections.defaultdict(list)
        vals = collections.defaultdict(set)
        for r in d['runs']:
            if r['agent'] in ('train', 'sasu_v8'):
                vals[r['agent']].add(r['validator'])
        shared = vals['train'] & vals['sasu_v8']
        for r in d['runs']:
            t = r['task']; H = d['held'][t]
            if not H or r['agent'] not in ('train', 'sasu_v8'):
                continue
            if vfilter == 'shared' and r['validator'] not in shared:
                continue
            got = set()
            for x in r['msgs']:
                if L.cls(x) == 'requirement':
                    got |= x['props'] & H
            share[(t, r['agent'])].append(len(got) / len(H)); cnt[(t, r['agent'])].append(len(got))
        res = {}
        if not shared and vfilter == 'shared':
            continue
        for kind, test in (('several', lambda s: s > 1), ('one-item', lambda s: s == 1)):
            diffs = [stt.mean(share[(t, 'train')]) - stt.mean(share[(t, 'sasu_v8')]) for t in {t for t, a in share}
                     if test(d['shape'][t]) and (t, 'train') in share and (t, 'sasu_v8') in share]
            res[kind] = diffs
            print(f'race {race} [{vfilter:6s}] {kind:9s} tasks {len(diffs):3d}  train - sasu_v8 share heard {stt.mean(diffs):+.3f}')
        B = 4000; boots = []
        s, o = res['several'], res['one-item']
        for _ in range(B):
            boots.append(stt.mean([random.choice(s) for _ in s]) - stt.mean([random.choice(o) for _ in o]))
        boots.sort()
        print(f'race {race} [{vfilter:6s}] DiD {stt.mean(s) - stt.mean(o):+.3f}  boot95 [{boots[int(.025*B)]:+.3f}, {boots[int(.975*B)]:+.3f}]  shared validators {len(shared)}')
