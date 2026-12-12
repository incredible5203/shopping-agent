"""Per agent, several-item tasks: how its property questions are shaped, and whether it narrows after a pacing reply."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L

def pq(r):
    """sequence of (width, class of the reply to it, class of the previous reply) over all messages"""
    out, prev = [], None
    for x in r['msgs']:
        c = L.cls(x)
        out.append((len(x['asked']), c, prev))
        prev = c
    return out

if __name__ == '__main__':
    for race in (49, 50, 51):
        d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
        print(f'== race {race}: several-item tasks; per agent: runs, msgs/run, first property question single, all single, '
              f'stacked reply paced, next question single after a pacing reply / after other replies, pass')
        rows = collections.defaultdict(lambda: collections.Counter())
        for r in d['runs']:
            if d['shape'][r['task']] <= 1:
                continue
            a = rows[r['agent']]
            a['runs'] += 1; a['pass'] += r['passed']
            seq = pq(r)
            a['msgs'] += len(seq)
            w = [s for s in seq if s[0] > 0]
            if w:
                a['withq'] += 1
                a['first1'] += w[0][0] == 1
                a['all1'] += all(s[0] == 1 for s in w)
            for i, (wd, c, prev) in enumerate(seq):
                if wd >= 2:
                    a['stk'] += 1; a['stk_paced'] += c == 'pacing'
                if wd >= 1 and i > 0:
                    if prev == 'pacing':
                        a['afterP'] += 1; a['afterP1'] += wd == 1
                    else:
                        a['afterO'] += 1; a['afterO1'] += wd == 1
        for ag, a in sorted(rows.items(), key=lambda kv: kv[1]['first1'] / max(1, kv[1]['withq'])):
            f = lambda n, dd: f'{a[n]/a[dd]:.0%}' if a[dd] else '  -'
            print(f"   {ag[:14]:14s} runs {a['runs']:3d} msgs/run {a['msgs']/a['runs']:.2f} first1 {f('first1','withq'):>4s} all1 {f('all1','withq'):>4s} "
                  f"stk_paced {f('stk_paced','stk'):>4s} (n={a['stk']:3d})  single|afterPacing {f('afterP1','afterP'):>4s} (n={a['afterP']:3d})  "
                  f"single|afterOther {f('afterO1','afterO'):>4s} (n={a['afterO']:3d})  pass {a['pass']/a['runs']:.0%}")
