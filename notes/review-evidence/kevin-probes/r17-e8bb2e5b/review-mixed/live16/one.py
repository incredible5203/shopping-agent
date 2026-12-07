"""Run one configuration; print one JSON line."""
import sys, json, collections
cfg = json.loads(sys.argv[1])
from tasks import encodings
agent, task = cfg['agent'], cfg['task']
enc = dict(encodings(task)[cfg['enc']])
kw = {k: cfg[k] for k in ('nopref', 'vocab', 'optional_q') if k in cfg}
if agent.startswith('x0'):
    from x0drive import run
    w, reqs, fb, tele = run(task, agent, enc, declare_unit=cfg['declared'], **kw)
    last = [x for s, f in fb for x in f][-1:] if fb else []
    models = collections.Counter(r['model'] for r in reqs)
    kinds = collections.Counter(r['kind'] for r in reqs)
else:
    import os
    if agent == 'x1prev': os.environ['X1_AGENT'] = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x1_497.py'
    from x1drive import run
    w, reqs, wf, log = run(task, enc, declare_unit=cfg['declared'], **kw)
    last = (wf.diagnostics[-2:] if wf else ['workflow not constructed'])
    models = collections.Counter(r['model'] for r in reqs)
    kinds = collections.Counter(r['kind'] for r in reqs)
b = [r['bytes'] for r in reqs]
tel_out = [e.get('outcome') for e in (tele if agent.startswith('x0') else log) if isinstance(e, dict) and e.get('event') == 'episode']
out = dict(cfg, end=tel_out[-2:], outcome=w.outcome, steps=len(w.calls), infer=len(reqs), total_bytes=sum(b), mean_bytes=round(sum(b) / len(b)) if b else 0, max_bytes=max(b) if b else 0,
           system_bytes=sorted({r['system_bytes'] for r in reqs}), msgs=len(w.messages), withdrawal_q=any('withdraw' in m for m in w.messages),
           messages=[m[:110] for m in w.messages], last=[str(x)[:200] for x in last], models=dict(models), kinds=dict(kinds),
           calls=[c['name'] for c in w.calls])
print(json.dumps(out))
