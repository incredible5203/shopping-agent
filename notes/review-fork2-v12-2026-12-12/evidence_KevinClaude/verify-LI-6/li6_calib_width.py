# Per-question calibration of the field reply model by agent and question width (single vs stacked), several-item tasks.
# expected = model probability that a P-marked label is revealed; actual = a P-marked label was named in the reply.
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6')
import li6_data as D
import li6_sim as SIM
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'
for name in ('r50', 'r51'):
    tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
    dist = SIM.outcome_table(name)
    agg = collections.defaultdict(lambda: [0, 0.0, 0])
    for t, info in tasks.items():
        if not info['several']:
            continue
        pts = info['points']
        for r in info['runs']:
            told = set()
            tag = r['agent'] if r['agent'] in ('train', 'sasu_v8') else 'rest of field'
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                tag = 'train-outage'
            for (m, reply), (kind, heard), qs in zip(r['pairs'], r['cls'], r['qs']):
                if len(qs) != 1:
                    continue
                labels, item = qs[0]
                iw = D.iwords(item)
                marks = ['P' if (D.is_point(pts, p, iw) and (p, iw) not in told) else 'N' for p in labels]
                pat = ''.join(marks)
                if 'P' not in pat:
                    for p in labels:
                        if p in heard:
                            told.add((p, iw))
                    continue
                e = sum(pr for o, pr in dist(pat) if isinstance(o, tuple))
                a = int(kind == 'requirement' and any(marks[k] == 'P' and labels[k] in heard for k in range(len(labels))))
                w = 'single' if len(labels) == 1 else ('stacked2' if len(labels) == 2 else ('stacked3' if len(labels) == 3 else 'stacked4+'))
                for key in ((tag, w), (tag, 'all')):
                    agg[key][0] += 1; agg[key][1] += e; agg[key][2] += a
                for p in labels:
                    if p in heard:
                        told.add((p, iw))
    print('==', name, '(questions naming at least one known point; model = this race, whole field)')
    for key in sorted(agg):
        n, e, a = agg[key]
        print(f'   {key[0]:13s} {key[1]:9s} questions {n:4d}  expected reveals {e:7.1f}  actual {a:4d}  actual-expected {a - e:+6.1f}  ({(a - e) / n:+.3f} per question)')
