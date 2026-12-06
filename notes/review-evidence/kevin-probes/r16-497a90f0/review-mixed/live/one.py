"""Run one configuration; print one JSON line."""
import sys, json, collections
cfg = json.loads(sys.argv[1])
from tasks import encodings
agent, task = cfg['agent'], cfg['task']
enc = dict(encodings(task)[cfg['enc']])
kw = {k: cfg[k] for k in ('nopref', 'vocab', 'optional_q') if k in cfg}
if agent in ('x0', 'x0sub'):
    from x0drive import run
    w, reqs, fb, tele = run(task, agent, enc, declare_unit=cfg['declared'], **kw)
    last = [x for s, f in fb for x in f][-1:] if fb else []
    models = collections.Counter(r['model'] for r in reqs)
    kinds = collections.Counter(r['kind'] for r in reqs)
else:
    from x1drive import run
    w, reqs, wf, log = run(task, enc, declare_unit=cfg['declared'], **kw)
    last = (wf.diagnostics[-2:] if wf else ['workflow not constructed'])
    models = collections.Counter(r['model'] for r in reqs)
    kinds = collections.Counter(r['kind'] for r in reqs)
b = [r['bytes'] for r in reqs]
out = dict(cfg, outcome=w.outcome, steps=len(w.calls), infer=len(reqs), total_bytes=sum(b), mean_bytes=round(sum(b) / len(b)) if b else 0, max_bytes=max(b) if b else 0,
           system_bytes=sorted({r['system_bytes'] for r in reqs}), msgs=len(w.messages), withdrawal_q=any('withdraw' in m for m in w.messages),
           messages=[m[:110] for m in w.messages], last=[str(x)[:200] for x in last], models=dict(models), kinds=dict(kinds),
           calls=[c['name'] for c in w.calls])
print(json.dumps(out))
