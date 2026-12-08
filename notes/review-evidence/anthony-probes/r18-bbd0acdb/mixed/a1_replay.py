"""A1: replay the recorded real responses (run3) on the DELIVERED bytes (X0 v21, X1 v20) and the recorded X1 v19 control.
Pure replay (no transform, no scripted continuation): after the recorded responses run out every call gets a network
error, exactly like the briefing's ReplayProxy. Per call: request identity vs the recorded upstream request, finish,
and the exceptions raised while processing that response (function:line)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C

print('staged identities:', json.dumps(C.stage()))
ENGINES = [('X0', C.X0, 'X0 v21 delivered'), ('X1', C.X1, 'X1 v20 delivered'), ('X1', C.X1V19, 'X1 v19 recorded (b393eeb4)')]
summary = []
for slot, path, label in ENGINES:
    for task in C.GOALS:
        rows = C.recorded(slot, task)
        res = C.run(path, task, lambda w: C.Hybrid(w, rows))
        print('=' * 12, label, task, C.GNAME[task], f'recorded={len(rows)}')
        per = C.first_exc_per_call(res, limit=4)
        for e in res.proxy.log:
            print(f"  call {e['i']:>2} {e['model']:<16} {e['shape']:<5} max={e['max_tokens']} src={e['src']} finish={e.get('finish')} req={e.get('req', '-')}"
                  + (f" diverged_from={e['diverged_from']}" if e.get('diverged_from') else ''))
            for fn, ln, msg in per.get(e['i'], []):
                print(f'       {fn}:{ln} | {msg[:200]}')
        ws = C.world_summary(res.world)
        ep = C.episode_outcome(res.events)
        print('  world:', ws['world_calls'], ws['calls'], 'orders', ws['orders'], 'declines', ws['declines'])
        print('  verdict:', res.verdict.category if res.verdict else None, '| episode event:', {k: ep.get(k) for k in ('outcome', 'steps', 'inference_calls', 'inference_attempts', 'step')} if ep else None,
              '| error:', res.error, '| hung:', res.hung)
        plan_repairs = [e for e in res.events if e.get('event') == 'plan_repair']
        if plan_repairs:
            print('  plan_repair events:', [(e.get('attempt'), e.get('error_class')) for e in plan_repairs])
        summary.append((label, C.GNAME[task], len(res.proxy.log), ws['world_calls'], res.verdict.category if res.verdict else None,
                        sum(1 for e in res.proxy.log if e.get('req') == 'exact'), sum(1 for e in res.proxy.log if e['src'].startswith('recorded'))))
print('\nSUMMARY label | goal | calls | world calls | verdict | exact-request calls | recorded calls used')
for row in summary:
    print(' | '.join(map(str, row)))
