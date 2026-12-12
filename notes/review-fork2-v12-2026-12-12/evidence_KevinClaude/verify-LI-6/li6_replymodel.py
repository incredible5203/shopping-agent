# Reply model by P/N pattern, several-item tasks, own attribution. Variants: whole field / train+sasu only;
# single-question messages only. Outcome: reveal@k (first named point revealed), pacing, confused, nopref, other.
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6')
import li6_data as D
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'


def model(tasks, agents=None, several=True, single_msg=True):
    tab = collections.defaultdict(collections.Counter)
    for t, info in tasks.items():
        if info['several'] != several:
            continue
        pts = info['points']
        for r in info['runs']:
            if agents and r['agent'] not in agents:
                continue
            told = set()
            for (m, reply), (kind, heard), qs in zip(r['pairs'], r['cls'], r['qs']):
                if not qs or (single_msg and len(qs) != 1):
                    continue
                for labels, item in qs:
                    iw = D.iwords(item)
                    marks = ['P' if (D.is_point(pts, p, iw) and (p, iw) not in told) else 'N' for p in labels]
                    pat = ''.join(marks[:3]) + ('+' if len(labels) > 3 else '')
                    if kind == 'requirement':
                        pos = [k for k, p in enumerate(labels) if p in heard]
                        out = f'reveal@{pos[0]}' if pos else 'reveal other'
                    else:
                        out = kind
                    tab[pat][out] += 1
                for labels, item in qs:
                    for p in labels:
                        if p in heard:
                            told.add((p, D.iwords(item)))
    return tab


def show(tab, keys=('P', 'N', 'PN', 'NP', 'NN', 'PNN', 'NPN', 'NNP', 'NNN', 'PP')):
    for pat in keys:
        s = tab.get(pat)
        if not s:
            continue
        n = sum(s.values())
        rv = sum(v for o, v in s.items() if o.startswith('reveal@') and int(o[7:]) < len(pat) and pat[int(o[7:])] == 'P')
        top = '  '.join(f'{k} {v / n:4.0%}' for k, v in sorted(s.items(), key=lambda kv: -kv[1])[:4])
        print(f'   {pat:5s} n={n:5d}  point revealed {rv / n:5.1%}   pacing {s["pacing"] / n:5.1%}   {top}')


if __name__ == '__main__':
    res = {}
    for name in ('r50', 'r51'):
        tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
        for label, agents, single in (('whole field, one-question messages', None, True), ('whole field, all messages', None, False),
                                      ('train+sasu_v8 only', ('train', 'sasu_v8'), True), ('sasu_v8 only', ('sasu_v8',), True)):
            tab = model(tasks, agents, True, single)
            res[(name, label)] = tab
            print('==', name, 'several-item,', label)
            show(tab)
    pickle.dump(res, open(f'{W}/replymodel.pkl', 'wb'))
