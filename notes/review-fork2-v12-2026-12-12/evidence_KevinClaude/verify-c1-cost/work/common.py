import sys, pickle, collections, math, random
sys.dont_write_bytecode = True
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost'
sys.path.insert(0, W + '/work')
import mystats as st

def load(race):
    d = pickle.load(open(f'{W}/work/r{race}.pkl', 'rb'))
    runs = d['runs']
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape, held, ties = {}, {}, []
    for t, g in by.items():
        sizes = collections.Counter(r['osize'] for r in g if r['placed'] and r['osize'])
        mc = sizes.most_common()
        shape[t] = mc[0][0] if mc else 0
        if len(mc) > 1 and mc[0][1] == mc[1][1] and (mc[0][0] > 1) != (mc[1][0] > 1):
            ties.append(t)
        held[t] = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
    return dict(runs=runs, by=by, shape=shape, held=held, ties=ties, scores=d['scores'])

def classify(r):
    w = [x for x in r['widths'] if x]
    if not w:
        return None
    s = sum(x == 1 for x in w) / len(w)
    return 'single' if s >= 2 / 3 else ('stacked' if s <= 1 / 3 else 'mixed')

def hshare(r, H):
    return len(r['heard'] & H) / len(H)

def within(D, drop=(), keep_agents=None):
    """Per several-item task with held and both groups: (task, single runs, stacked runs)."""
    out = []
    for t, g in D['by'].items():
        if D['shape'][t] <= 1 or not D['held'][t]:
            continue
        S, K = [], []
        for r in g:
            if r['agent'] in drop or (keep_agents is not None and r['agent'] not in keep_agents):
                continue
            c = classify(r)
            if c == 'single': S.append(r)
            elif c == 'stacked': K.append(r)
        if S and K:
            out.append((t, S, K))
    return out

def summarize(D, rows, label):
    dh = [st.mean(hshare(r, D['held'][t]) for r in S) - st.mean(hshare(r, D['held'][t]) for r in K) for t, S, K in rows]
    dp = [st.mean(float(r['passed']) for r in S) - st.mean(float(r['passed']) for r in K) for t, S, K in rows]
    res = {}
    for name, xs in (('heard', dh), ('passed', dp)):
        m, lo, hi, p = st.tci(xs)
        blo, bhi = st.boot_mean(xs)
        sp, sn, sgp = st.sign_test(xs)
        wp = st.wilcoxon(xs)
        res[name] = dict(m=m, lo=lo, hi=hi, p=p, blo=blo, bhi=bhi, sp=sp, sn=sn, sgp=sgp, wp=wp, n=len(xs))
    tabs = [(sum(r['passed'] for r in S), len(S), sum(r['passed'] for r in K), len(K)) for t, S, K in rows]
    rd, var = st.mh_rd(tabs)
    chi2, cp = st.cmh(tabs)
    res['mh'] = dict(rd=rd, lo=rd - 1.96 * math.sqrt(var), hi=rd + 1.96 * math.sqrt(var), chi2=chi2, p=cp)
    res['nS'] = sum(len(S) for t, S, K in rows); res['nK'] = sum(len(K) for t, S, K in rows)
    return res

def fmt(res, label):
    h, p, mh = res['heard'], res['passed'], res['mh']
    return (f"{label}: tasks={h['n']} single={res['nS']} stacked={res['nK']}\n"
            f"   heard  {h['m']*100:+6.1f} t95[{h['lo']*100:+.1f},{h['hi']*100:+.1f}] p={h['p']:.3f} boot[{h['blo']*100:+.1f},{h['bhi']*100:+.1f}] sign {h['sp']}+/{h['sn']}- p={h['sgp']:.3f} wil p={h['wp']:.3f}\n"
            f"   passed {p['m']*100:+6.1f} t95[{p['lo']*100:+.1f},{p['hi']*100:+.1f}] p={p['p']:.3f} boot[{p['blo']*100:+.1f},{p['bhi']*100:+.1f}] sign {p['sp']}+/{p['sn']}- p={p['sgp']:.3f} wil p={p['wp']:.3f}\n"
            f"   MH-RD(run-level) {mh['rd']*100:+.1f} [{mh['lo']*100:+.1f},{mh['hi']*100:+.1f}] CMH chi2={mh['chi2']:.2f} p={mh['p']:.4f}")
