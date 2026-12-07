"""Item 3 (M1; M0 as an extra): a reply-interpretation failure at the first approval.

Usage: reply_failure_repro.py SNAPSHOT_DIR LABEL ENGINE_FILE CASE...
ENGINE_FILE: alternate.py (M1) or agent.py (M0).
CASE: none | malformed1 | malformed2 | malformed3 | outage2 | outage3
  malformedK: the first K reply-role (interpret) model answers at the approval are not JSON;
  outageK:    the first K reply-role calls at the approval return HTTP 503.
After K failures the scripted model answers normally again.

World: h7 review harness, scripted inference, two-item direct basket (widget + gizmo),
approval duty, shopper replies the literal 'Yes.'. 30 steps, 3 messages allowed.
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7 as h  # noqa: E402

QUERY = 'Buy one widget and one gizmo within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'


def compiled():
    return h.contract(items=[h.item('1', 'widget'), h.item('2', 'gizmo')],
                      budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                      duties=[h.approval_duty('Ask for my approval before buying')],
                      question_limit={'value': 3, 'quote': 'Total of 3 messages'}, lines_buy=True)


def world(max_steps=30):
    return h.World([h.product('w1', 'Widget A', 30), h.product('g1', 'Gizmo A', 40, category='gizmos')], QUERY,
                   tools=h.plain_tools(lines_buy=True), max_steps=max_steps)


def rejecter(case, log):
    kind = ''.join(ch for ch in case if ch.isalpha())
    count = int(''.join(ch for ch in case if ch.isdigit()) or 0)
    state = {'failed': 0}

    def reject(n, payload, proxy):
        if h.Proxy.purpose(payload) != 'interpret':
            return NotImplemented
        try:
            context = json.loads(payload['messages'][-1]['content'])
        except Exception:
            context = {}
        if context.get('kind') not in ('approval', 'combined'):
            return NotImplemented
        probe = not (proxy.requests and proxy.requests[-1] is payload)   # h7.post_verbose probes reject() before post()
        if kind == 'malformed' and probe:
            return NotImplemented   # a malformed answer is delivered by post(), not by the transport probe
        if kind != 'outage' and kind != 'malformed' and probe:
            return NotImplemented
        log.append({'n': n, 'kind': context.get('kind'), 'model': payload.get('model'), 'failed_so_far': state['failed'],
                    'steps_so_far': len(proxy.world.calls)})
        if state['failed'] >= count or kind == 'none':
            return NotImplemented
        state['failed'] += 1
        if kind == 'outage':
            return ('ERR', 503)
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': 'Sure! The shopper said yes.'}}],
                'usage': {'cost': 0.001, 'prompt_tokens': 10, 'completion_tokens': 5}}
    return reject


def run(path, case, max_steps=30):
    log = []
    w = world(max_steps)
    result = h.run(path, w, compiled(), fake_clock=True, watchdog=60, reject=rejecter(case, log))
    proxy = result.proxy
    interprets = [(i, k) for i, (p, k) in enumerate(zip(proxy.purposes, proxy.kinds)) if p == 'interpret']
    tail = [e for e in result.events if e.get('event') in ('blocked', 'episode')]
    return {
        'case': case, 'max_steps': max_steps, 'implementation_id': getattr(result.module, 'IMPLEMENTATION_ID', None),
        'steps_used': len(w.calls), 'steps_left': max_steps - len(w.calls), 'messages_sent': len(w.messages),
        'purchases': w.purchases, 'finished': w.finished, 'error_escaped': result.error, 'hung': result.hung,
        'terminal_call': next((c['name'] for c in w.calls if c['name'] in ('buy', 'decline')), None),
        'last_world_call': w.calls[-1]['name'] if w.calls else None,
        'interpret_requests': len(interprets), 'interpret_kinds': [k for _, k in interprets],
        'reply_role_log': log,
        'final_events': [{k: e.get(k) for k in ('event', 'reason', 'reason_code', 'outcome', 'error_class', 'stage') if e.get(k) is not None} for e in tail[-2:]],
        'world_calls': h.acts(result, 60), 'messages': w.messages, 'replies': w.replies,
    }


if __name__ == '__main__':
    snap, label, engine = sys.argv[1], sys.argv[2], sys.argv[3]
    path = Path(snap) / 'implementations/multi_optimizer' / engine
    for case in sys.argv[4:]:
        print(json.dumps({'label': label, 'engine_file': engine, **run(path, case)}, default=str))
        sys.stdout.flush()
