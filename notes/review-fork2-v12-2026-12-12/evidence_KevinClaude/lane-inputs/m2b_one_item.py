# (2) One-item tasks: same schedule for train v1 (fork_2 v0: no P-D effect in one-item tasks, no A') and sasu_v8 in
# race 50; train v2 (v8) has A' in race 51. Compares each run's asked sequence (the lane under the schedule):
# first property, rank of every held-back point, points named per run; task-level pairing.
import sys, collections, itertools
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core


def seq_of(r):
    seq = []
    per_msg = []
    for i, props, iw, kind, heard in core.asked_sequence(r):
        per_msg.append(props)
        for p in props:
            if p not in seq:
                seq.append(p)
    return seq, per_msg


for name in ('r50', 'r51'):
    runs = core.load(name)
    task, spread = core.prepare(runs)
    print('=' * 20, name)
    rank = collections.defaultdict(collections.Counter)
    named = collections.defaultdict(list)
    paired = []
    first_pairs = collections.Counter()
    for t, info in sorted(task.items()):
        if info['several']:
            continue
        pts = info['held']
        per = {}
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            tag = r['agent'] + ('*' if (name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L')) else '')
            seq, per_msg = seq_of(r)
            per.setdefault(tag, []).append((seq, per_msg, r))
            for p in pts:
                if p in seq:
                    k = seq.index(p)
                    rank[tag]['rank %s' % (k if k < 6 else '6+')] += 1
                else:
                    rank[tag]['never'] += 1
            named[tag].append(sum(1 for p in pts if p in seq))
        if 'train' in per and 'sasu_v8' in per:
            tr = sum(sum(1 for p in pts if p in s) for s, _, _ in per['train']) / len(per['train'])
            sa = sum(sum(1 for p in pts if p in s) for s, _, _ in per['sasu_v8']) / len(per['sasu_v8'])
            paired.append((t, len(pts), tr, sa))
    for tag in sorted(rank):
        s = rank[tag]; n = sum(s.values())
        print(f'  {tag:9s} points {n:3d}  ' + '  '.join(f'{k}: {v / n:4.0%}' for k, v in sorted(s.items())))
        print(f'            points named per run: mean {sum(named[tag]) / len(named[tag]):.2f} over {len(named[tag])} runs')
    better = sum(1 for _, _, tr, sa in paired if tr > sa)
    worse = sum(1 for _, _, tr, sa in paired if tr < sa)
    print(f'  task-level (one-item, tasks with points): train names more points on {better} tasks, fewer on {worse}, '
          f'equal on {sum(1 for _, n, tr, sa in paired if tr == sa and n)} (of {sum(1 for _, n, _, _ in paired if n)} with a point);'
          f' sum train {sum(tr for *_, tr, sa in paired):.1f} vs sasu {sum(sa for *_, tr, sa in paired):.1f}')
