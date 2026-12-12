"""Part 2: the source's adaptive rule (first question stacked; single after a pacing reply) against P-D-like single
questions, within several-item tasks, classified by the run's FIRST property question (a decision made before any
reply, so not conditioned on whether the shopper paced) and, separately, by agent policy."""
import collections, math, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st
import labels as L

def first_width(r):
    for x in r['msgs']:
        if x['asked']:
            return len(x['asked'])
    return 0

def adaptive_consistent(r):
    """first property question stacked; after a pacing reply every later property question single;
    before it every property question stacked (lanes with one label left excepted: allow singles)"""
    seen_pacing = False
    first = True
    for x in r['msgs']:
        w = len(x['asked'])
        if w:
            if first and w < 2:
                return False
            first = False
            if seen_pacing and w >= 2:
                return False
        if L.cls(x) == 'pacing':
            seen_pacing = True
    return not first

def paced(r):
    return any(L.cls(x) == 'pacing' for x in r['msgs'])

def compare(race, d, groupA, groupB, label, agents_ok=None):
    """groupA/groupB: functions run->bool. Difference A minus B within several-item tasks with held-back properties."""
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    dh, dp, tables = [], [], []
    nA = nB = 0
    compA, compB = collections.Counter(), collections.Counter()
    for t, g in by.items():
        if d['shape'][t] <= 1 or not d['held'][t]:
            continue
        H = d['held'][t]
        A = [r for r in g if (agents_ok is None or r['agent'] in agents_ok) and groupA(r)]
        B = [r for r in g if (agents_ok is None or r['agent'] in agents_ok) and groupB(r)]
        if not A or not B:
            continue
        fh = lambda rs: st.mean(len(r['heard'] & H) / len(H) for r in rs)
        fp = lambda rs: st.mean(float(r['passed']) for r in rs)
        dh.append(fh(A) - fh(B)); dp.append(fp(A) - fp(B))
        a = sum(r['passed'] for r in A); c = sum(r['passed'] for r in B)
        tables.append((a, len(A) - a, c, len(B) - c))
        nA += len(A); nB += len(B)
        compA.update(r['agent'] for r in A); compB.update(r['agent'] for r in B)
    if not dh:
        print(f'  race {race} {label}: no task with both'); return None
    mh, lh, hh, ph = st.t_ci(dh); bl, bh = st.boot_ci(dh)
    mp, lp, hp, pp = st.t_ci(dp); bpl, bph = st.boot_ci(dp)
    chi2, cp, orr, rd, rdv = st.cmh(tables)
    sgn = st.sign_test(dp)
    print(f'  race {race} {label}: tasks {len(dh)}, runs A {nA} / B {nB}')
    print(f'     held-back heard A-B {mh:+.3f}  t95 [{lh:+.3f},{hh:+.3f}] p={ph:.3f}  boot95 [{bl:+.3f},{bh:+.3f}]')
    print(f'     passed A-B (task mean) {mp:+.3f}  t95 [{lp:+.3f},{hp:+.3f}] p={pp:.3f}  boot95 [{bpl:+.3f},{bph:+.3f}]  sign {sgn[0]}+/{sgn[1]}- p={sgn[2]:.3f}')
    rd2, v2 = st.mh_rd(tables); blo, bhi = st.mh_rd_boot(tables)
    print(f'     passed, MH risk difference {rd2:+.3f}  Sato95% [{rd2-1.96*math.sqrt(v2):+.3f},{rd2+1.96*math.sqrt(v2):+.3f}]  task-boot95% [{blo:+.3f},{bhi:+.3f}]  CMH p={cp:.3f}  MH-OR {orr:.2f};'
          f' pooled A {sum(x[0] for x in tables)}/{nA}  B {sum(x[2] for x in tables)}/{nB}')
    print(f'     A agents: ' + ', '.join(f'{k} {v}' for k, v in compA.most_common(6)) + (' ...' if len(compA) > 6 else ''))
    print(f'     B agents: ' + ', '.join(f'{k} {v}' for k, v in compB.most_common(6)) + (' ...' if len(compB) > 6 else ''))
    return dh, dp, tables

if __name__ == '__main__':
    for race in (49, 50, 51):
        d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
        # agent policy: share of several-item runs whose first property question is single
        fs = collections.defaultdict(lambda: [0, 0])
        for r in d['runs']:
            if d['shape'][r['task']] > 1:
                w = first_width(r)
                if w:
                    fs[r['agent']][0] += 1; fs[r['agent']][1] += w == 1
        single_agents = {a for a, (n, k) in fs.items() if k / n >= 0.95}
        adaptive_agents = {a for a, (n, k) in fs.items() if k / n <= 0.05}
        degenerate = {'cruz'}
        print(f'== race {race}: single-first agents {sorted(single_agents)}; adaptive agents {len(adaptive_agents)}; mixed {sorted(set(fs) - single_agents - adaptive_agents)}')
        compare(race, d, lambda r: first_width(r) >= 2, lambda r: first_width(r) == 1,
                'A = first question stacked, B = first question single (all agents)')
        compare(race, d, lambda r: first_width(r) >= 2, lambda r: first_width(r) == 1,
                'same, without cruz', agents_ok=set(fs) - degenerate)
        compare(race, d, lambda r: r['agent'] in adaptive_agents, lambda r: r['agent'] in single_agents - degenerate,
                'A = adaptive-policy agents, B = single-first-policy agents (cruz out)')
        compare(race, d, lambda r: first_width(r) >= 2 and paced(r), lambda r: first_width(r) == 1,
                'A = first stacked AND paced (post-treatment subgroup), B = first single (cruz out)', agents_ok=set(fs) - degenerate)
        compare(race, d, lambda r: first_width(r) >= 2 and not paced(r), lambda r: first_width(r) == 1,
                'A = first stacked, never paced (post-treatment subgroup), B = first single (cruz out)', agents_ok=set(fs) - degenerate)
        print()
