"""First-question classification (pre-reply) within several-item tasks, my own parser, shape and statistics."""
import pickle, collections, sys
sys.path.insert(0, '.')
from stats import mean, t_ci, boot, mh_rd
from pace import key
from pacelabels import pacing_set, shapes
from width import width
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'

def first_w(r):
    for m, rep in r['steps']:
        w = width(m)[0]
        if w: return w
    return 0

def prep(race):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    S = shapes(runs); P = pacing_set(race, runs)
    spread = collections.defaultdict(set)
    for r in runs:
        for m, rep in r['steps']: spread[key(rep)].add(r['task'])
    for r in runs:
        r['fw'] = first_w(r)
        r['paced'] = any(key(rep) in P for m, rep in r['steps'])
        r['req'] = sum(1 for m, rep in r['steps'] if len(spread[key(rep)]) < 3)
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    reqtask = {t for t, g in by.items() if sum(r['req'] > 0 for r in g) >= 2}
    return runs, S, by, reqtask

def compare(by, tasks, A, B, outcome=lambda r: float(r['passed'])):
    tables, diffs = [], []
    nA = nB = 0
    for t in tasks:
        g = by[t]
        a = [r for r in g if A(r)]; b = [r for r in g if B(r)]
        if a and b:
            tables.append((sum(outcome(r) for r in a), len(a), sum(outcome(r) for r in b), len(b)))
            diffs.append(mean(outcome(r) for r in a) - mean(outcome(r) for r in b))
            nA += len(a); nB += len(b)
    if not diffs: return None
    mh = mh_rd(tables); mlo, mhi = boot(lambda s: mh_rd(s), tables)
    m, lo, hi, p = t_ci(diffs); bl, bh = boot(lambda s: mean(s), diffs)
    return dict(k=len(diffs), nA=nA, nB=nB, mh=mh, mlo=mlo, mhi=mhi, m=m, lo=lo, hi=hi, p=p, bl=bl, bh=bh,
                pa=sum(x[0] for x in tables), pb=sum(x[2] for x in tables))

def show(label, res):
    if res is None: print(f'   {label}: none'); return
    print(f"   {label:58s} tasks {res['k']:2d} runs {res['nA']:4d}/{res['nB']:3d} pass {res['pa']:.0f}/{res['pb']:.0f} | MH {res['mh']*100:+5.1f} boot [{res['mlo']*100:+5.1f},{res['mhi']*100:+5.1f}] | task-mean {res['m']*100:+5.1f} t[{res['lo']*100:+5.1f},{res['hi']*100:+5.1f}] p={res['p']:.2f}")

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs, S, by, reqtask = prep(race)
        sev = [t for t in by if S[t] > 1]
        sevreq = [t for t in sev if t in reqtask]
        theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))
        sevheld = [t for t in sev if theirs['held'].get(t)]
        agents = {r['agent'] for r in runs}
        print(f'== race {race}: several-item {len(sev)}, with >=2 runs hearing a task-specific reply {len(sevreq)}, with reviewer-held props {len(sevheld)}')
        for tname, tasks in (('several+held(reviewer)', sevheld), ('several+req(mine)', sevreq), ('all several', sev)):
            for aname, ok in (('all agents', agents), ('no cruz', agents - {'cruz'}), ('no cruz/Meridian', agents - {'cruz', 'Meridian'})):
                if aname == 'no cruz/Meridian' and 'Meridian' not in agents: continue
                res = compare(by, tasks, lambda r: r['agent'] in ok and r['fw'] >= 2, lambda r: r['agent'] in ok and r['fw'] == 1)
                show(f'{tname}, {aname}: first stacked - first single', res)
