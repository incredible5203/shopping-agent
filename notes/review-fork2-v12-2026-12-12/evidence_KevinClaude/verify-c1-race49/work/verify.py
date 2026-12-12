"""Verification of finding C1-race49-row-not-a-PD-measure.

Part A: width_within_task's classification (>=2/3 of property questions single -> 'single'; <=1/3 -> 'stacked'),
        several-item tasks (most common placed-order size > 1) with held-back properties (heard in >= 2 runs).
        Per-task differences single minus stacked; t interval, sign test, MH risk difference, task bootstrap.
Part B: composition of race 49's 'single' group: agent, first question width, whether a pacing reply came BEFORE the
        first single question, whether the run follows the source's adaptive pattern.
Part C: classification by the FIRST property question (single = width 1, stacked = width >= 2), all agents and
        without cruz, reported in BOTH sign conventions.
"""
import collections
import pickle
import sys

sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work')
import stats as st  # noqa: E402

W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work'


def prep(race):
    runs = pickle.load(open(f'{W}/race{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape, held = {}, {}
    for t, g in by.items():
        sizes = collections.Counter(r['order_n'] for r in g if r['placed'] and r['order_n'])
        shape[t] = sizes.most_common(1)[0][0] if sizes else 0
        held[t] = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
    return runs, by, shape, held


def width_class(r):
    w = [x[0] for x in r['seq'] if x[0]]
    if not w:
        return None
    share = sum(v == 1 for v in w) / len(w)
    return 'single' if share >= 2 / 3 else 'stacked' if share <= 1 / 3 else 'mixed'


def first_width(r):
    for x in r['seq']:
        if x[0]:
            return x[0]
    return 0


def compare(by, shape, held, is_single, is_stacked, keep=lambda r: True):
    """single minus stacked, per task; returns dict of results."""
    dh, dp, tables, comp_s, comp_k, units = [], [], [], collections.Counter(), collections.Counter(), []
    for t, g in by.items():
        if shape[t] <= 1 or not held[t]:
            continue
        H = held[t]
        S = [r for r in g if keep(r) and is_single(r)]
        K = [r for r in g if keep(r) and is_stacked(r)]
        if not S or not K:
            continue
        hs = st.mean(len(r['heard'] & H) / len(H) for r in S)
        hk = st.mean(len(r['heard'] & H) / len(H) for r in K)
        ps = st.mean(float(r['passed']) for r in S)
        pk = st.mean(float(r['passed']) for r in K)
        dh.append(hs - hk)
        dp.append(ps - pk)
        tab = (sum(r['passed'] for r in S), len(S), sum(r['passed'] for r in K), len(K))
        tables.append(tab)
        units.append((hs - hk, ps - pk, tab))
        comp_s.update(r['agent'] for r in S)
        comp_k.update(r['agent'] for r in K)
    res = {'tasks': len(dh), 'nS': sum(comp_s.values()), 'nK': sum(comp_k.values()), 'comp_s': comp_s, 'comp_k': comp_k}
    res['heard'] = st.t_interval(dh)
    res['heard_sign'] = st.sign_test(dh)
    res['passed'] = st.t_interval(dp)
    res['passed_sign'] = st.sign_test(dp)
    res['mhrd'] = st.mh_rd(tables)
    res['mhrd_boot'] = st.boot(lambda us: st.mh_rd([u[2] for u in us]), units)
    res['passed_boot'] = st.boot(lambda us: st.mean(u[1] for u in us), units)
    res['heard_boot'] = st.boot(lambda us: st.mean(u[0] for u in us), units)
    res['pooled'] = (sum(t[0] for t in tables), sum(t[1] for t in tables), sum(t[2] for t in tables), sum(t[3] for t in tables))
    return res


def show(label, res, flip=False):
    f = -1 if flip else 1
    conv = 'stacked minus single' if flip else 'single minus stacked'

    def iv(x):
        m, lo, hi, p = x
        a, b = sorted((f * lo, f * hi))
        return f'{100 * f * m:+5.1f} pts  t95 [{100 * a:+5.1f}, {100 * b:+5.1f}]  p={p:.2f}'

    def bv(x):
        a, b = sorted((f * x[0], f * x[1]))
        return f'[{100 * a:+5.1f}, {100 * b:+5.1f}]'
    hs = res['heard_sign'] if not flip else (res['heard_sign'][1], res['heard_sign'][0], res['heard_sign'][2])
    ps = res['passed_sign'] if not flip else (res['passed_sign'][1], res['passed_sign'][0], res['passed_sign'][2])
    pool = res['pooled']
    print(f'  {label} [{conv}] tasks={res["tasks"]} runs single={res["nS"]} stacked={res["nK"]}')
    print(f'     heard  {iv(res["heard"])}  boot {bv(res["heard_boot"])}  sign {hs[0]}+/{hs[1]}- p={hs[2]:.2f}')
    print(f'     passed {iv(res["passed"])}  boot {bv(res["passed_boot"])}  sign {ps[0]}+/{ps[1]}- p={ps[2]:.2f}')
    print(f'     passed MH-RD {100 * f * res["mhrd"]:+5.1f} pts  task-boot {bv(res["mhrd_boot"])}   pooled single {pool[0]}/{pool[1]} '
          f'({pool[0] / pool[1]:.1%}) stacked {pool[2]}/{pool[3]} ({pool[2] / pool[3]:.1%})')


def main():
    for race in (49, 50, 51):
        runs, by, shape, held = prep(race)
        print(f'===== race {race}: runs {len(runs)}, several-item tasks {sum(1 for t in shape if shape[t] > 1)}, '
              f'with held-back {sum(1 for t in shape if shape[t] > 1 and held[t])}')
        # Part A
        a = compare(by, shape, held, lambda r: width_class(r) == 'single', lambda r: width_class(r) == 'stacked')
        show('A width-share classification (the plan\'s table)', a)
        print('     single group by agent:', dict(a['comp_s'].most_common()))
        # Part C
        c_all = compare(by, shape, held, lambda r: first_width(r) == 1, lambda r: first_width(r) >= 2)
        show('C first-question classification, all agents', c_all)
        print('     first-single agents:', dict(c_all['comp_s'].most_common(8)))
        c_nc = compare(by, shape, held, lambda r: first_width(r) == 1, lambda r: first_width(r) >= 2,
                       keep=lambda r: r['agent'] != 'cruz')
        show('C first-question classification, without cruz', c_nc)
        show('C first-question classification, without cruz', c_nc, flip=True)
        print()


if __name__ == '__main__':
    main()
