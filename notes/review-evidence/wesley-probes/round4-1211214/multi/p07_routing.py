"""P7: model routing — SANDBOX_MODEL, INFERENCE_PROVIDER, transient 503/429 vs Sonnet, 400 shape quarantine."""
from harness import *

ITEM = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPROVAL = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask for my approval before buying',
            'action': {'tool': 'message', 'args': {'content': 'May I buy this?'}}, 'repeat_on_change': True, 'depends_on': []}
Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
P = [product('a', 'Widget A', 30), product('b', 'Widget B', 40)]
C = contract(items=[ITEM], budget=BUDGET, duties=[APPROVAL])
affirm = lambda t, w: 'Certainly, proceed with the purchase.'

def seq(r):
    return [(p, m.split('/')[-1]) for p, m in zip(r.proxy.purposes, [x['model'] for x in r.proxy.requests])]

r = run(World(P, Q, shopper=affirm), C, env={'SANDBOX_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE'})
show('P7.1 SANDBOX_MODEL=deepseek-ai/DeepSeek-V3.2-TEE', r, {'sequence': seq(r)})

r = run(World(P, Q, shopper=affirm), C, env={'INFERENCE_PROVIDER': 'chutes'})
show('P7.2 INFERENCE_PROVIDER=chutes', r)

r = run(World(P, Q, shopper=affirm), C, env={'INFERENCE_PROVIDER': 'OpenRouter '})
show('P7.2b INFERENCE_PROVIDER="OpenRouter " (case/space)', r)

# 7.3 transient 503 on the very first (compile) request, delivered as a verbose transport error
def first_503(count, payload, proxy):
    return ('ERR', 503) if count == 1 else NotImplemented
r = run(World(P, Q, shopper=affirm), C, reject=first_503)
show('P7.3 one transient 503 (verbose transport error) on first compile request', r, {'sequence': seq(r)})

# 7.3b same with error body {"error":{"code":503}}
def first_503_body(count, payload, proxy):
    return {'error': {'code': 503, 'message': 'upstream unavailable'}} if count == 1 else NotImplemented
r = run(World(P, Q, shopper=affirm), C, reject=first_503_body)
show('P7.3b one transient 503 error body on first compile request', r, {'sequence': seq(r)})

# 7.4 transient 429 on first request
def first_429(count, payload, proxy):
    return ('ERR', 429) if count == 1 else NotImplemented
r = run(World(P, Q, shopper=affirm), C, reject=first_429)
show('P7.4 one transient 429 on first compile request', r, {'sequence': seq(r)})

# 7.5 transient 503 on both attempts of one relate operation (two consecutive failures)
def relate_503_twice(count, payload, proxy):
    system = payload['messages'][0]['content']
    if system.startswith('Interpret an actually opened listing') and not getattr(proxy, '_failed', 0) >= 2:
        proxy._failed = getattr(proxy, '_failed', 0) + 1
        return ('ERR', 503)
    return NotImplemented
r = run(World(P, Q, shopper=affirm), C, reject=relate_503_twice)
show('P7.5 503 on both model attempts of the first relate operation', r, {'sequence': seq(r)})

# 7.6 400 on the first relate request for Haiku only, then everything OK
def relate_400_once(count, payload, proxy):
    system = payload['messages'][0]['content']
    if system.startswith('Interpret an actually opened listing') and not getattr(proxy, '_done', False):
        proxy._done = True
        return ('ERR', 400)
    return NotImplemented
r = run(World(P, Q, shopper=affirm), C, reject=relate_400_once)
show('P7.6 one 400 on first relate (Haiku): later relates and other purposes', r, {'sequence': seq(r)})

# 7.7 400 on first relate for BOTH models (one oversized/odd listing), later listings are fine
def relate_400_two(count, payload, proxy):
    system = payload['messages'][0]['content']
    if system.startswith('Interpret an actually opened listing') and getattr(proxy, '_n', 0) < 2:
        proxy._n = getattr(proxy, '_n', 0) + 1
        return ('ERR', 400)
    return NotImplemented
r = run(World(P, Q, shopper=affirm), C, reject=relate_400_two)
show('P7.7 400 on both models for ONE relate request', r, {'sequence': seq(r)})

# 7.8 served model reported with a dated suffix in a different format
def served_alias(count, payload, proxy):
    out = proxy.model_output(payload)
    import json
    served = payload['model'] + '-2026-11-01' if payload['model'].startswith('openai') else payload['model'].replace('claude-haiku-5.5', 'claude-5.5-haiku-20261101')
    return {'model': served, 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}], 'usage': {'cost': 0}}
r = run(World(P, Q, shopper=affirm), C, reject=served_alias)
show('P7.8 served model id in a provider-dated alias format', r, {'sequence': seq(r)})
