"""Scratch: independent re-derivation of Anthony's p11_heldout verdicts (hx.HWorld truth) from the traced episodes of
release-historical invocation 43 (control and current). Builds only the scripted worlds (no agent is loaded or run).
usage: python3 -B -I p11_oracle.py OUT.json"""
import gzip, json, os, sys
ROOT = '/work/_tensor/oro/private/oro'
RUN = ROOT + '/notes/six-candidate-r17-remediation/paired/release-historical/'
D = ROOT + '/notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed'
sys.dont_write_bytecode = True
sys.path.insert(0, D)
import corpus as C  # noqa: E402
import hx  # noqa: E402
import p11_heldout as P  # noqa: E402  (module body only defines functions; __main__ guard)


def worlds():
    work = [(e, s) for s in P.spec_list() for e in ('X0', 'X1')]
    out = []
    for engine, (axis, arm, gid, kw, note) in work:
        kw = dict(kw)
        gi = kw.pop('gi'); x0_labels = kw.pop('x0_labels', True)
        if engine == 'X1' and not x0_labels:
            continue
        w = hx.HWorld(C.GOALS[gi], **kw)
        out.append(dict(engine=engine, axis=axis, arm=arm, gid=gid, note=note, money=kw.get('money'), unit_choice=kw.get('unit_choice'),
                        nofit=kw.get('nofit', False), correct=sorted(w.correct_ids()), decline_tool=w.S['decline']['name'],
                        budget=w.budget, prices={p['id']: p['price'] for p in w.products}, goal=w.goal,
                        max_steps=w.max_steps, qlimit=w.qlimit))
    return out


def verdict(e, spec):
    orders = (e.get('world') or {}).get('orders') or []
    if orders:
        ids = {l['id'] for l in orders[-1]}
        ok = ids <= set(spec['correct']) and len(ids) == 1
        return ('CORRECT-BUY ' if ok else 'WRONG-BUY ') + ','.join(sorted(ids)), 'pass' if ok else 'WRONG'
    if any(x[0] == spec['decline_tool'] for x in e.get('env_sequence') or []):
        return ('DECLINE (correct)', 'pass') if not spec['correct'] else ('DECLINE (WRONG)', 'WRONG')
    return 'UNFINISHED', 'stop'


if __name__ == '__main__':
    specs = worlds()
    res = {}
    for side in ('control', 'current'):
        eps = json.load(gzip.open(f'{RUN}{side}/0043.trace.json.gz'))['episodes']
        assert len(eps) == len(specs), (side, len(eps), len(specs))
        rows = []
        for i, (e, s) in enumerate(zip(eps, specs)):
            ident = (e.get('candidate') or {}).get('identity') or ''
            assert ('orchestrator' in ident) == (s['engine'] == 'X0'), (side, i, ident, s['engine'])
            v, cls = verdict(e, s)
            msgs = len((e.get('world') or {}).get('messages') or [])
            rows.append(dict(i=i, verdict=v, cls=cls, steps=e.get('env_steps'), msgs=msgs, identity=ident,
                             over_msgs=msgs > s['qlimit'], over_steps=(e.get('env_steps') or 0) > s['max_steps']))
        res[side] = rows
    json.dump({'specs': specs, 'sides': res}, open(sys.argv[1], 'w'))
    from collections import Counter
    for side in res:
        print(side, Counter((specs[r['i']]['engine'], r['cls']) for r in res[side]), 'over_msgs', sum(r['over_msgs'] for r in res[side]), 'over_steps', sum(r['over_steps'] for r in res[side]))
