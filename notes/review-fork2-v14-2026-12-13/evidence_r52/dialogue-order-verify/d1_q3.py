"""w-8e8a: q3 known-first cases (sasu) vs train on same task; per-task held heard."""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
def sign_p(k, n):
    if n == 0: return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
sp, by, vocab, cnt = vcls.annotate(runs)
A, REF = 'train', 'sasu_v8'
qm = lambda r: [m for m in r['msgs'] if m['q']]
def show(r):
    s = f"   {r['agent']:8s} {r['validator']} {'P' if r['passed'] else '.'} held={sorted(r['held'])} heard={sorted(r['heard'] & r['held'])}\n"
    for m in r['msgs']:
        s += f"      [{m['step']}] {('|'.join(m['q'][0]) + ' @ ' + m['q'][1]) if m['q'] else 'NP: ' + m['text'][:70]}  -> {m['cls']}{(':' + m['subj']) if m.get('subj') else ''}\n"
    return s
tot = collections.Counter(); hi = lo = 0; d = 0
for t, g in sorted(by.items()):
    if not g[0]['world'].startswith('w-8e8a'): continue
    a = [r for r in g if r['agent'] == A]; b = [r for r in g if r['agent'] == REF]
    ha = sum(len(r['heard'] & r['held']) for r in a) / 2; hb = sum(len(r['heard'] & r['held']) for r in b) / 2
    d += ha - hb; hi += ha > hb; lo += ha < hb
    q3b = [r for r in b if len(qm(r)) > 2 and qm(r)[2]['q'][0][0] in r['known']]
    q3a = [r for r in a if len(qm(r)) > 2 and qm(r)[2]['q'][0][0] in r['known']]
    if len(q3b) > len(q3a):
        print(f'== {t} sasu q3 known-first {len(q3b)} train {len(q3a)}; held heard per run train {ha} sasu {hb}')
        for r in a + b: print(show(r), end='')
print(f'w-8e8a held points heard (per-task mean) train-sasu summed {d:+.1f}; tasks train higher {hi} lower {lo} p={sign_p(hi, hi+lo):.3f}')
