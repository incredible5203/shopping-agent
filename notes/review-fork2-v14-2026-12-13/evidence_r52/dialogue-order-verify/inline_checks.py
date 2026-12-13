"""Saved copies of the verifier's inline checks. Usage: python3 -I -B inline_checks.py NAME
NAME: nonprop_ctx | choose_tasks | r50_np_timing | shopper_determinism | fc_vs_held | combined_signs | pool_cls"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
D = '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify'
sys.path.insert(0, D)
from vq import parse_q
import vcls
def L(f): return [r for r in pickle.load(open(f'{D}/{f}', 'rb')) if not r.get('missing')]
fw = lambda r: r['writes'][0][0] if r['writes'] else 10 ** 6
name = sys.argv[1]
if name == 'nonprop_ctx':
    for r in L('r52.pkl'):
        if r['agent'] not in ('train', 'sasu_v8') or all(parse_q(m['text']) for m in r['msgs']): continue
        print('=====', r['agent'], r['task'], r['world'][:6], r['validator'], 'passed', r['passed'], 'firstwrite', fw(r) if r['writes'] else None, 'steps', r['steps'], 'nmsg', len(r['msgs']))
        for m in r['msgs']:
            print('  [%d]%s %s' % (m['step'], '' if parse_q(m['text']) else ' **NP**', m['text'][:160])); print('       -> %s' % m['reply'][:160])
elif name == 'choose_tasks':
    runs = L('r52.pkl'); sp, by, vocab, cnt = vcls.annotate(runs)
    tasks = sorted({r['task'] for r in runs if r['agent'] == 'train' and any((not m['q']) and m['step'] < fw(r) for m in r['msgs'])})
    for t in tasks:
        print('==', t, by[t][0]['world'][:6], 'field pass', sum(r['passed'] for r in by[t]), '/', len(by[t]))
        for r in by[t]:
            if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'): continue
            print('  %-8s %s %s fc=%-26s held=%s heard=%s | %s' % (r['agent'], r['validator'], 'P' if r['passed'] else '.', r['fc'], sorted(r['held']), sorted(r['heard'] & r['held']),
                  ' ; '.join(('|'.join(m['q'][0]) if m['q'] else 'NP<' if m['step'] < fw(r) else 'NP>') + '->' + m['cls'] + ('' if m['q'] else ' [' + m['reply'][:90] + ']') for m in r['msgs'])))
elif name == 'r50_np_timing':
    for r in L('r50all.pkl'):
        if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'): continue
        w = r['writes'][0] if r['writes'] else None
        for m in r['msgs']:
            if not parse_q(m['text']):
                print(r['agent'], r['task'], r['validator'], 'msg step', m['step'], 'first cart call', (w[0], w[1]) if w else None, 'pre-cart' if m['step'] < fw(r) else 'post-cart', '|', m['text'][:70])
elif name == 'shopper_determinism':
    runs = L('r52.pkl'); sp, by, vocab, cnt = vcls.annotate(runs)
    g = collections.defaultdict(collections.Counter)
    for r in runs:
        if r['msgs'] and r['msgs'][0]['q']:
            g[(r['task'], r['msgs'][0]['text'].strip().lower())][r['msgs'][0]['cls']] += 1
    multi = [v for v in g.values() if sum(v.values()) >= 3]
    print('identical message-1 text on same task, groups with >=3 runs:', len(multi), 'all same class:', sum(1 for v in multi if len(v) == 1))
    print('t-315f89e286 "what processor or memory would you like for the business laptop?":', dict(g[('t-315f89e286', 'what processor or memory would you like for the business laptop?')]))
elif name == 'fc_vs_held':
    runs = L('r52.pkl'); sp, by, vocab, cnt = vcls.annotate(runs)
    c = collections.Counter((r['fc'] if not r['passed'] else 'PASS', 'all held heard' if not (r['held'] - r['heard']) else 'missed held') for r in runs)
    for k, v in sorted(c.items()): print(k, v)
elif name == 'combined_signs':
    def sp(k, n):
        m = min(k, n - k); return min(1, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
    rows = [('never-listed all runs r50+r51+r52 (d3_never.out)', 15 + 20 + 16, 9 + 5 + 9),
            ('never-listed full-budget r50+r51+r52 (d3_never.out)', 12 + 15 + 12, 8 + 5 + 9),
            ('held heard full-budget r50+r51+r52 (d3_never.out)', 9 + 11 + 10, 14 + 15 + 9),
            ('m1 known-first r50+r51+r52 (d1_known_*.out)', 9 + 10 + 10, 8 + 8 + 6),
            ('lost-slot runs, pass better/worse than sasu mean r51+r52 (d2_cost.out)', 2 + 3, 5 + 4),
            ('w-8e8a dialogue-stage tasks train more/fewer (d3_stage_r52.out)', 5, 0)]
    for label, a, b in rows: print(f'{label}: {a} vs {b}, sign p={sp(min(a, b), a + b):.4f}')
elif name == 'pool_cls':
    runs = L('r52.pkl'); sp, by, vocab, cnt = vcls.annotate(runs)
    seen = {}
    for r in runs:
        for m in r['msgs']:
            if sp.get(m['nk'], 0) >= vcls.POOL: seen[m['nk']] = m['cls']
    for k, c in sorted(seen.items(), key=lambda x: x[1]): print(c, '|', k[:120])
    print(collections.Counter(seen.values()))
    for ag in ('train', 'sasu_v8', 'Curlew2'):
        c = collections.Counter((r['world'][:6], m['cls']) for r in runs if r['agent'] == ag for m in r['msgs'] if m['q'])
        print(ag, sorted(c.items()))
