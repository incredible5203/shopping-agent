# Race reply behaviour in several-item tasks, from the whole field: for each single-item question, each named property
# is P (a known held-back point of that item) or N; the reply is classed with shopper_replies (+ race-51 templates).
# Output: P(outcome | pattern) where outcome = reveal at position k / pacing / confused / no preference / other.
import sys, collections, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core


def model(name, agents=None, several=True):
    runs = core.load(name); task, _ = core.prepare(runs)
    tab = collections.defaultdict(collections.Counter)
    for t, info in task.items():
        if info['several'] != several:
            continue
        wmap, _ = core.clusters(info, agents=('train', 'sasu_v8'))
        pc = core.point_cluster(info, wmap)
        for r in info['runs']:
            if agents and r['agent'] not in agents:
                continue
            for i, props, iw, kind, heard in core.asked_sequence(r):
                c = core.cluster_of(iw, wmap) if several else 'ITEM'
                if c is None:
                    continue
                pat = ''.join('P' if (p in pc and (pc[p] in (None, c) or not several)) else 'N' for p in props[:3])
                if len(props) > 3:
                    pat += '+'
                if kind == 'requirement':
                    pos = [k for k, p in enumerate(props) if p in heard]
                    out = f'reveal@{pos[0]}' if pos else 'reveal other'
                else:
                    out = kind
                tab[pat][out] += 1
    return tab


if __name__ == '__main__':
    res = {}
    for name in ('r50', 'r51'):
        for sev in (True, False):
            tab = model(name, several=sev)
            res[(name, sev)] = tab
            print('==', name, 'several-item' if sev else 'one-item', '(all agents)')
            for pat in sorted(tab, key=lambda k: (len(k), k)):
                s = tab[pat]; n = sum(s.values())
                if n < 15:
                    continue
                print(f'   {pat:5s} n={n:5d}  ' + '  '.join(f'{k} {v / n:4.0%}' for k, v in sorted(s.items(), key=lambda kv: -kv[1])))
    pickle.dump(res, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/reply_model.pkl', 'wb'))
