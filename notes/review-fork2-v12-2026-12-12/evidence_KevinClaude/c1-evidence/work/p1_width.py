"""Part 1a: the within-task single-vs-stacked comparison (width_within_task.py's definitions), with task-level
statistics, agent composition, an agent-collapsed variant and a stratified pass test."""
import collections, pickle, sys, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st

def classify(r):
    widths = [len(x['asked']) for x in r['msgs']]
    widths = [w for w in widths if w]
    if not widths:
        return None
    share = sum(w == 1 for w in widths) / len(widths)
    if share >= 2 / 3:
        return 'single'
    if share <= 1 / 3:
        return 'stacked'
    return 'mixed'

def report(race, d, unit='run', label=''):
    runs, shape, held = d['runs'], d['shape'], d['held']
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    dh, dp, tables, comp = [], [], [], collections.Counter()
    pertask = []
    for t, g in by.items():
        if shape[t] <= 1 or not held[t]:
            continue
        H = held[t]
        groups = {'single': [], 'stacked': []}
        if unit == 'run':
            for r in g:
                c = classify(r)
                if c in groups:
                    groups[c].append((len(r['heard'] & H) / len(H), float(r['passed']), r['agent']))
        else:  # agent-task unit: average an agent's runs of the same class
            acc = collections.defaultdict(list)
            for r in g:
                c = classify(r)
                if c in groups:
                    acc[(r['agent'], c)].append(r)
            for (a, c), rs in acc.items():
                groups[c].append((st.mean(len(r['heard'] & H) / len(H) for r in rs), st.mean(float(r['passed']) for r in rs), a))
        if groups['single'] and groups['stacked']:
            S, K = groups['single'], groups['stacked']
            dh.append(st.mean(x[0] for x in S) - st.mean(x[0] for x in K))
            dp.append(st.mean(x[1] for x in S) - st.mean(x[1] for x in K))
            pertask.append((t, [x[1] for x in S], [x[1] for x in K], [x[0] for x in S], [x[0] for x in K]))
            if unit == 'run':
                a = sum(x[1] for x in S); b = len(S) - a; c = sum(x[1] for x in K); dd = len(K) - c
                tables.append((a, b, c, dd))
            for x in S: comp[('single', x[2])] += 1
            for x in K: comp[('stacked', x[2])] += 1
    n = len(dh)
    m, lo, hi, p = st.t_ci(dh)
    blo, bhi = st.boot_ci(dh)
    sp, sn, sgp = st.sign_test(dh)
    _, wp = st.wilcoxon_p(dh)
    print(f'race {race} [{unit}] tasks={n}  units single={sum(v for k,v in comp.items() if k[0]=="single")} stacked={sum(v for k,v in comp.items() if k[0]=="stacked")}')
    print(f'   held-back heard, single-stacked: mean {m:+.3f}  t95% [{lo:+.3f},{hi:+.3f}] p={p:.3f}  boot95% [{blo:+.3f},{bhi:+.3f}]  sign {sp}+/{sn}- p={sgp:.3f}  wilcoxon p={wp:.3f}')
    m, lo, hi, p = st.t_ci(dp)
    blo, bhi = st.boot_ci(dp)
    sp, sn, sgp = st.sign_test(dp)
    _, wp = st.wilcoxon_p(dp)
    print(f'   passed, single-stacked:          mean {m:+.3f}  t95% [{lo:+.3f},{hi:+.3f}] p={p:.3f}  boot95% [{blo:+.3f},{bhi:+.3f}]  sign {sp}+/{sn}- p={sgp:.3f}  wilcoxon p={wp:.3f}')
    if tables:
        chi2, cp, orr, rd, rdv = st.cmh(tables)
        rd2, v2 = st.mh_rd(tables); blo, bhi = st.mh_rd_boot(tables)
        print(f'   CMH (pass, stratified by task): chi2={chi2:.2f} p={cp:.3f} MH-OR={orr:.2f}  MH-RD={rd2:+.3f} Sato95% [{rd2-1.96*math.sqrt(v2):+.3f},{rd2+1.96*math.sqrt(v2):+.3f}] task-boot95% [{blo:+.3f},{bhi:+.3f}]')
        tot_pass_S = sum(a for a,b,c,dd in tables); tot_S = sum(a+b for a,b,c,dd in tables)
        tot_pass_K = sum(c for a,b,c,dd in tables); tot_K = sum(c+dd for a,b,c,dd in tables)
        print(f'   pooled pass: single {tot_pass_S}/{tot_S} ({tot_pass_S/tot_S:.1%}), stacked {tot_pass_K}/{tot_K} ({tot_pass_K/tot_K:.1%})')
    agents_s = collections.Counter({k[1]: v for k, v in comp.items() if k[0] == 'single'})
    agents_k = collections.Counter({k[1]: v for k, v in comp.items() if k[0] == 'stacked'})
    print('   single group by agent:', ', '.join(f'{a} {v}' for a, v in agents_s.most_common()))
    print('   stacked group by agent:', ', '.join(f'{a} {v}' for a, v in agents_k.most_common(8)), '...')
    return pertask

if __name__ == '__main__':
    for race in (49, 50, 51):
        d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
        report(race, d, 'run')
        report(race, d, 'agent-task')
        print()
