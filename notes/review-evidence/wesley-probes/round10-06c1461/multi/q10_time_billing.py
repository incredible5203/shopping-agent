"""Q10: time caps and billing/model policy.
(a) Slow model: every inference takes S simulated seconds unless the agent's own proxy.timeout is shorter (then it times out
    as a transport error). 8 candidate widgets -> many relate calls. Reports the simulated time of the last inference end and
    of the agent's return, relative to its first clock read; ORO's default per-problem sandbox limit is 300 s.
(b) ORO_MINER_MODEL_PIN=anthropic/claude-sonnet-5 (approved model) on an ordinary 2-candidate task.
(c) First interpret call answered with an unpriced HTTP 503.
(d) All successful responses omit usage.cost.
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

APPR = approval_duty('Ask for my approval before buying')
Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
BUD = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}


def world(n):
    return World([product(f'w{i}', f'Widget {i}', 20 + i, colour='red') for i in range(n)], Q, shopper=lambda t, w: 'Yes.', max_steps=30)


def no_cost(i, payload, proxy):
    return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(proxy.model_output(payload))}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 5}}


if __name__ == '__main__':
    for agent in AGENTS:
        for secs in (20, 40, 44):
            w = world(8)
            r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), fake_clock=True, tick=0.001, infer_seconds=secs)
            calls = r.proxy.clock['calls'] if hasattr(r.proxy, 'clock') and r.proxy.clock else []
            last_end = max((e for _, e, _ in calls), default=1000.0) - 1000.0
            timeouts = sum(1 for s, e, lim in calls if secs > lim)
            line(f'Q10.a slow model {secs}s/call, 8 candidates', r, f'inferences={len(calls)} timed_out={timeouts} last_inference_end={last_end:.0f}s agent_return={r.simulated:.0f}s over300={last_end > 300}')
        w = world(2)
        r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), env={'ORO_MINER_MODEL_PIN': SONNET}, fake_clock=True)
        line('Q10.b pin=anthropic/claude-sonnet-5', r, f'models={dict(Counter(x["model"] for x in r.proxy.requests))} purposes={dict(Counter(r.proxy.purposes))} events={[e.get("event") for e in r.events if "config" in str(e.get("event")) or e.get("event")=="blocked"][-3:]}')
        w = world(2)
        r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), env={'ORO_MINER_MODEL_PIN': HAIKU}, fake_clock=True)
        line('Q10.b pin=anthropic/claude-haiku-5.5', r, f'models={dict(Counter(x["model"] for x in r.proxy.requests))}')
        state = {'done': False}

        def reject_first_interpret(i, payload, proxy, state=state):
            if not state['done'] and Proxy.purpose(payload) == 'interpret':
                state['done'] = True
                return ('ERR', 503)
            return NotImplemented
        w = world(2)
        r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), reject=reject_first_interpret, fake_clock=True)
        line('Q10.c unpriced 503 on first interpret', r, f'models_by_purpose={[(p, m["model"].split("/")[1]) for p, m in zip(r.proxy.purposes, r.proxy.requests) if p == "interpret"]}')
        w = world(2)
        r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), reject=no_cost, fake_clock=True)
        line('Q10.d successful responses without usage.cost', r, f'models={dict(Counter(x["model"] for x in r.proxy.requests))}')
