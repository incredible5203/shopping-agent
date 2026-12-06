"""F1 (M0-N8): malformed inference envelopes reach policy checks without escaping exceptions."""
from common import *
import json as J
def mk(kind):
    def reject(n, p, proxy):
        if n != 1: return NotImplemented
        if kind == 'list content': msg = {'content': [{'type': 'text', 'text': '{}'}]}
        elif kind == 'fenced bad json': msg = {'content': '```json\n{"complete": tru}\n```'}
        elif kind == 'fenced ok + reasoning': msg = {'content': '```json\n' + J.dumps(proxy.compiled) + '\n```'}
        elif kind == 'fenced ok, wrong served model': msg = {'content': '```json\n' + J.dumps(proxy.compiled) + '\n```'}
        body = {'model': p['model'] if 'wrong' not in kind else 'openai/gpt-x', 'choices': [{'finish_reason': 'stop', 'message': msg}], 'usage': {'cost': 0.001}}
        if 'reasoning' in kind: body['usage']['reasoning_tokens'] = 5
        return body
    return reject
for name, target in ALL:
    for kind in ('list content', 'fenced bad json', 'fenced ok + reasoning', 'fenced ok, wrong served model'):
        for pin in (None, 'anthropic/claude-haiku-5.5'):
            w = h.World([h.product('a', 'Widget A', 30)], QUERY)
            r = run(target, w, compiled(), reject=mk(kind), env={'ORO_MINER_MODEL_PIN': pin} if pin else None)
            print(f'{name:6s} {kind:30s} pin={bool(pin)!s:5s} err={r.error} infer={len(r.proxy.requests)} buy={bool(w.purchases)} env={len(w.calls)} stop={stops(r)[-1:]}', flush=True)
