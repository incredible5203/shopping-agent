"""Key exhaustion mid-episode on the team harness: after K good inference calls every inference returns the given error."""
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L, r16_mixed_live_responders as R
O = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/'
PATHS = {'x0': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'x1': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py', 'x0prev': O + 'x0_497.py', 'x1prev': O + 'x1_497.py'}
BODIES = {'403-key': (403, L.KEY_LIMIT_BODY), '402-insufficient': (402, L.INSUFFICIENT_BODY), '402-session': (402, L.SESSION_EXHAUSTED_BODY), '402-inflight': (402, L.INFLIGHT_BODY)}
for eng in ('x0', 'x1', 'x0prev', 'x1prev'):
    for name, (status, body) in BODIES.items():
        for k in (0, 4):
            live = L.LiveWorld('t-275498f5da', wording='cart')
            honest = (R.x0 if eng.startswith('x0') else R.x1)(live, 'honest'); n = {'c': 0}
            def resp(payload, proxy):
                n['c'] += 1
                return honest(payload, proxy) if n['c'] <= k else L.ProviderError(status, body)
            run = L.run_engine(L.load_engine(eng[:2].upper(), path=PATHS[eng]), live, resp, watchdog=600)
            ends = [e.get('outcome') for e in run.events if isinstance(e, dict) and e.get('event') == 'episode']
            print(json.dumps(dict(engine=eng, error=name, good_calls=k, total_requests=len(run.proxy.requests), after_error=len(run.proxy.requests) - k, steps=len(live.calls), end=ends[-1:], exc=run.error)), flush=True)
