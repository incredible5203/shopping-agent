"""D1 verification: known (leave-one-out held) point listed first, by message index; task-paired sign test; conversion.
Usage: python3 -I -B d1_known.py PKL A REF"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
def sign_p(k, n):
    if n == 0: return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
A, REF = sys.argv[2], sys.argv[3]
sp, by, vocab, cnt = vcls.annotate(runs)
def qmsgs(r):
    return [m for m in r['msgs'] if m['q']]
for scope in ('all', 'w-8e8a', 'w-0a1d', 'w-b8a5'):
    print('==== scope', scope)
    ins = lambda r: scope == 'all' or r['world'].startswith(scope)
    for ag in (A, REF):
        R = [r for r in runs if r['agent'] == ag and ins(r)]
        out = []
        for idx in range(3):
            n = k = conv = 0
            for r in R:
                qs = qmsgs(r)
                if len(qs) > idx:
                    m = qs[idx]; n += 1
                    if m['q'][0][0] in r['known']:
                        k += 1
                        conv += m['cls'] == 'req' and m['subj'] and m['subj'].lstrip('~') == m['q'][0][0]
            out.append(f'q{idx+1}: known-first {k}/{n} = {100*k/max(n,1):.0f}% (heard as requirement {conv})')
        # any position
        n = k = conv = 0; cls = collections.Counter()
        for r in R:
            for m in qmsgs(r):
                n += 1
                if m['q'][0][0] in r['known']:
                    k += 1; cls[m['cls']] += 1
                    conv += m['cls'] == 'req' and m['subj'].lstrip('~') == m['q'][0][0]
        first_lab = sum(1 for r in R if qmsgs(r) and qmsgs(r)[0]['q'][0][0] in r['held'])
        first_heard = sum(1 for r in R if qmsgs(r) and qmsgs(r)[0]['q'][0][0] in r['held'] and qmsgs(r)[0]['q'][0][0] in r['heard'])
        print(f'  {ag:8s} ' + ' | '.join(out) + f' | all q: {k}/{n}, first label known -> requirement on it {conv}/{k} classes {dict(cls)} | run first label held {first_lab}, heard {first_heard}')
    # task-paired message-1 share
    hi = lo = 0
    for t, g in by.items():
        a = [r for r in g if r['agent'] == A and ins(r) and qmsgs(r)]
        b = [r for r in g if r['agent'] == REF and ins(r) and qmsgs(r)]
        if not a or not b: continue
        sa = sum(qmsgs(r)[0]['q'][0][0] in r['known'] for r in a) / len(a)
        sb = sum(qmsgs(r)[0]['q'][0][0] in r['known'] for r in b) / len(b)
        hi += sa > sb; lo += sa < sb
    print(f'  task-paired m1 known-first: {A} higher {hi}, lower {lo}, sign p={sign_p(hi, hi+lo):.3f}')
