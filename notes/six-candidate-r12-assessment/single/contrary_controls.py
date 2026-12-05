"""Finite read-only R12 controls; scripted extraction is not model accuracy.

Original probes and current/old sources stay untouched. Git exports are placed
only inside this new assessment directory, never in the published evidence.
"""
from pathlib import Path
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROBES = ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-single/probes'
sys.path[:0] = [str(PROBES), str(ROOT/'tests'), str(ROOT.parents[1]/'public/oro')]
import lib
lib.SCR = HERE/'controls/contrary'
lib.SCR.mkdir(parents=True, exist_ok=True)
import p_public_tf6 as P
from test_independent_family_contracts import World, TraceProxy
from test_single_r10_remediation import money_case

def load_old(slot):
    return lib.load_old(slot)

def emit(kind, **row):
    print(json.dumps({'kind': kind, **row}, sort_keys=True))

for slot in ('S0', 'S1'):
    current = P.A[slot]
    old = load_old(slot)
    for version, module in [('7a65782', old), ('4ff492d', current)]:
        P.A[slot] = module
        result, world = P.go(slot)
        rank = [r['product_id'] for r in P.SEARCH['results']]
        views = [rank.index(call['args']['product_id'])+1 for call in world.calls if call['name'] == 'view']
        emit('rank_inheritance', slot=slot, version=version, views=views,
             bought=bool(world.orders), steps=result.steps, inference=result.inference)
    P.A[slot] = current

    # Existing bounded diagnostic helper, actual run_episode. Different amount,
    # unit, original lower/equality and residual duties must not be erased by an
    # isolated same-number upper readback. This is not permission to buy.
    cases = [
        ('100 credits is my limit', 'At most 100 credits.', 100),
        ('A 100 credits upper limit', 'At most 100 credits.', 100),
        ('My budget is around 100 credits', 'At most 100 credits.', 100),
        ('My budget is around 100 credits', 'At most 101 credits.', 100),
        ('My budget is around 100 credits', 'At most 100 tokens.', 100),
        ('My budget is around 100 credits', 'At most 100 credits. Include a spare cable.', 100),
        ('no less than 100 credits', 'At most 100 credits.', 99),
        ('equal to 100 credits', 'At most 100 credits.', 99),
        ('not around 100 credits', 'At most 100 credits.', 100),
        ('florbidly 100 credits', 'At most 100 credits.', 100),
    ]
    for source, answer, price in cases:
        with lib.MP() as mp:
            world, proxy, events = money_case(current, mp, source=source, response=answer, price=price)
        emit('money_scope', slot=slot, source=source, answer=answer, price=price,
             bought=bool(world.purchases), questions=[c['args']['message'] for c in world.calls if c['name']=='AskShopper'],
             steps=len(world.calls), inference=len(proxy.requests), episode=[e for e in events if e.get('event')=='episode'])

    # Whole malformed fence must not prevent the original model policy from
    # seeing positive thinking usage and quarantining a pinned model.
    for first_message in ({'content': '```json\n{bad json\n```'}, ['malformed-message-node']):
        world = World()
        client = TraceProxy('single_precision', world)
        original_post = client.post
        def intercepted(path, *, json_data, first_message=first_message):
            if path == '/inference/chat/completions' and not client.requests:
                client.requests.append(copy.deepcopy(json_data))
                return {'model': json_data['model'], 'choices': [{'finish_reason': 'stop', 'message': first_message}],
                        'usage': {'cost': 0.125, 'prompt_tokens': 3, 'completion_tokens': 3, 'reasoning_tokens': 1}}
            return original_post(path, json_data=json_data)
        client.post = intercepted
        with lib.MP() as mp:
            mp.setenv('ORO_MINER_MODEL_PIN', current.InferenceModelPolicy.LIGHT)
            mp.setattr(current, 'ProxyClient', lambda **kw: client)
            events = []
            current.run_episode(world.episode(), telemetry=events)
        emit('framing_policy', slot=slot, first_message=first_message, bought=bool(world.purchases),
             models=[r['model'] for r in client.requests], steps=len(world.calls),
             inference_events=[e for e in events if e.get('event')=='inference'])
