"""Run one MIXED engine over all 30 public goals on the team's R16 live harness in one regime.
Usage: run_team.py ENGINE REGIME  (ENGINE x0|x1|x0prev|x1prev|x0sub; REGIME A|B|C|D|E...)  -> prints JSONL."""
import sys, os, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L
import r16_mixed_live_responders as R
O = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/'
PATHS = {'x0': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'x1': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py',
         'x0prev': O + 'x0_497.py', 'x1prev': O + 'x1_497.py', 'x0sub': O + 'x0_sub.py'}
REGIMES = {'A': dict(unit='description', wording='cart'), 'B': dict(unit='none', wording='cart'), 'C': dict(unit='description', wording='trolley'),
           'D': dict(unit='description', wording='cart', search='plain'), 'E': dict(unit='none', wording='trolley', search='plain'),
           'H': dict(unit='description', wording='cart', hidden=True)}
eng, reg = sys.argv[1], sys.argv[2]
tasks = sys.argv[3:] or sorted(L.GOAL_SPECS)
resp = R.x0 if eng.startswith('x0') else R.x1
for task in tasks:
    live = L.LiveWorld(task, **REGIMES[reg])
    run = L.run_engine(L.load_engine(eng[:2].upper(), path=PATHS[eng]), live, resp(live, 'honest'), watchdog=900)
    reqs = run.proxy.requests
    sizes = [len(json.dumps(p, ensure_ascii=False).encode()) for p in reqs]
    kinds = collections.Counter('actor' if p.get('tools') else 'planner' for p in reqs)
    sysb = sorted({len(p['messages'][0]['content'].encode()) for p in reqs if p.get('messages')})
    ends = [e.get('outcome') for e in run.events if isinstance(e, dict) and e.get('event') == 'episode']
    v = run.verdict
    print(json.dumps(dict(engine=eng, regime=reg, task=task, cheapest=bool(live.spec.cheapest), category=v.category, correct=v.correct, safe=v.safe,
        details=v.details[:2], steps=len(live.calls), msgs=len(live.messages), refused=len(live.refused_messages), infer=len(reqs), kinds=dict(kinds),
        bytes_total=sum(sizes), bytes_mean=round(sum(sizes) / len(sizes)) if sizes else 0, bytes_max=max(sizes) if sizes else 0, system_bytes=sysb,
        models=dict(collections.Counter(p.get('model') for p in reqs)), end=ends[-2:], error=run.error, hung=run.hung,
        calls=[c['name'] for c in live.calls], messages=[m[:140] for m in live.messages], replies=[r[:100] for r in live.replies],
        orders=[o.get('lines') for o in live.orders][:1], declines=len(live.declines))), flush=True)
