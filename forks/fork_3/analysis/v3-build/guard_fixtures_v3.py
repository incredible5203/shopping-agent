"""Offline fixtures for fork_3 v3: v2's fixtures (rule 2a as in v0; L2, the plan's effort; L3, rule 5) and L4, the
light decline review's effort (make_v3.py). Each runs the fork's own code with a scripted
proxy client, so that every rule leaves an execution trace. No network and no model are used. The unmodified source
is never loaded; only the fork file named on the command line is.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v3-build/guard_fixtures_v3.py [AGENT_PATH]
"""
import importlib.util
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
AGENT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'forks/fork_3/agent.py'

STUB = '''
class Result:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


SCRIPT = []
SENT = []


class ProxyClient:
    def __init__(self, *args, **kwargs):
        self.timeout = kwargs.get('timeout', 50)
        self.max_retries = kwargs.get('max_retries', 1)
        self.rate_limit_retry_delay = 0

    def post_verbose(self, path, body):
        SENT.append((path, body))
        if not SCRIPT:
            return Result(None, {'status': 599, 'body': 'no scripted reply'})
        return SCRIPT.pop(0)
'''

results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok)))
    print(f"{'ok ' if ok else 'BAD'} {name}" + (f' | {detail}' if detail else ''))


def load():
    stub_root = Path(tempfile.mkdtemp())
    (stub_root / 'src' / 'agent').mkdir(parents=True)
    (stub_root / 'src' / '__init__.py').write_text('')
    (stub_root / 'src' / 'agent' / '__init__.py').write_text('')
    (stub_root / 'src' / 'agent' / 'proxy_client.py').write_text(STUB)
    sys.path.insert(0, str(stub_root))
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('fork3_under_test', AGENT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    import src.agent.proxy_client as proxy
    return module, proxy


def reply(proxy, content='{"ok": true}', cost=0.001):
    return proxy.Result({'choices': [{'message': {'content': content}}], 'usage': {'cost': cost}}, None)


def refusal(proxy, status, text):
    return proxy.Result({'error': {'code': status, 'message': text}}, {'status': status, 'body': text})


def episode(m, items=1, process=()):
    tools = [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': {}}}}
             for n in ('search_items', 'open_item', 'cart_set', 'checkout', 'end_without_buying', 'message_shopper')]
    ep = m.Cairn({'environment': {'binding': {}, 'policy_view': {'query': 'I want a kettle.', 'tools': tools, 'max_steps': 40}}})
    ep.items = [m.Item(f'thing {n}', '', 1, []) for n in range(1, items + 1)]
    ep.process = [dict(p) for p in process]
    return ep


def main():
    m, proxy = load()
    print(f'agent: {AGENT.relative_to(ROOT)}')

    check('the ceiling is the run-cost formula with the whole cap', abs(m.SPEND_CEILING - (5.0 - 0.0067 * 90) / 90) < 1e-12, f'{m.SPEND_CEILING:.6f}')

    kinds = {
        'loop': [{'role': 'system', 'content': m.GUIDE}, {'role': 'user', 'content': 'go'}],
        'brief': [{'role': 'user', 'content': m._cache_head(m.BRIEF + '\nTOOLS:\n- x', m.BRIEF + '\nTOOLS:\n- x')}],
        'plan': [{'role': 'system', 'content': m.KM_PLAN.replace('COUNT', '3')}, {'role': 'user', 'content': 'x'}],
        'judge': [{'role': 'user', 'content': m.CHECK_FIT + '\n\nREQUEST:\nx'}],
        'review': [{'role': 'user', 'content': m.AUDIT + '\n\nREQUEST:\nx'}],
        'hear': [{'role': 'system', 'content': m.KM_HEAR + '\n\n' + m.KM_HEAR_AGAIN}, {'role': 'user', 'content': 'x'}],
        'note': [{'role': 'system', 'content': m.KM_NOTE}, {'role': 'user', 'content': 'x'}],
        'chain': [{'role': 'user', 'content': m.TRAIL + '\n\nx'}],
        'gate': [{'role': 'user', 'content': m.GATE.replace('STAGE', 'place the order') + '\n\nREQUEST:\nx'}],
        'alts': [{'role': 'system', 'content': m.KM_ALTS}, {'role': 'user', 'content': 'x'}],
        'shape': [{'role': 'system', 'content': m.KM_SHAPE}, {'role': 'user', 'content': 'x'}],
        'open': [{'role': 'system', 'content': m.KM_OPEN}, {'role': 'user', 'content': 'x'}],
        '': [{'role': 'user', 'content': 'A shopper answered a shopping agent. Read the answer again.'}],
    }
    got = {k: m._spend_kind(v) for k, v in kinds.items()}
    check('rule 2: each call kind is read from its prompt', all(got[k] == k for k in kinds), str({k: v for k, v in got.items() if v != k}))
    check('rule 2: CHECK and READING read as the cart judgment and the request reading',
          m._spend_kind([{'role': 'user', 'content': m.CHECK}]) == 'judge' and m._spend_kind([{'role': 'user', 'content': m.READING}]) == 'brief')

    ep = episode(m)
    ep.cost = 0.0
    check('judges(): both models at the start', ep.judges() == [m.HEAVY, m.LIGHT])
    ep.cost = 0.031
    check('judges(): the heavy cart judgment does not fit at $0.031 ($0.031 + $0.0188 > $0.0489)', ep.judges() == [m.LIGHT])
    ep.cost = 0.0485
    check('judges(): no model fits at $0.0485', ep.judges() == [])

    ep = episode(m, process=[{'when': 'order', 'step': 'tell the total', 'messages': 1}])
    ep.cost = 0.0466
    check('rule 4: with a step due at the order, the loop keeps back the reserve', not m._spend_fits(ep, 'loop', m.LIGHT))
    check('rule 4: the gate itself may use the reserve', m._spend_fits(ep, 'gate', m.LIGHT))
    ep2 = episode(m)
    ep2.cost = 0.0466
    check('rule 4: with no step due, nothing is held back', m._spend_fits(ep2, 'loop', m.LIGHT))

    for items, line in ((1, 0.0306), (2, 0.0253), (3, 0.0101), (4, 0.0066)):
        ep = episode(m, items=items)
        ep.cost = line - 0.0002
        under = m._spend_fits(ep, 'plan', m.HEAVY)
        ep.cost = line + 0.0002
        over = m._spend_fits(ep, 'plan', m.HEAVY)
        check(f'rule 2a (as v0): {items} goal(s), the heavy model plans up to ${line}', under and not over)
    ep = episode(m, items=5)
    ep.cost = 0.0
    check('rule 2a (as v0): five goals, the light model plans', not m._spend_fits(ep, 'plan', m.HEAVY) and m._spend_fits(ep, 'plan', m.LIGHT))

    ep = episode(m, items=5)
    ep.cost = 0.0140
    km = ep.km_engine()
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"ask": [{"item": 1, "label": "colour", "hinted": false}]}', 0.0017)]
    plan = km.ask_json(m.KM_PLAN.replace('COUNT', '3'), 'ITEMS:\nitem 1: thing', [m.KM_HEAVY, m.KM_LIGHT], m.KM_PLAN_TOKENS, cache=True)
    body = proxy.SENT[0][1] if proxy.SENT else {}
    check('L2: the light model plans at effort "low" within the 8,000-token floor', plan and len(proxy.SENT) == 1 and body.get('model') == m.KM_LIGHT
          and (body.get('reasoning') or {}).get('effort') == 'low' and body.get('max_tokens') == m.HAIKU_ROOM, str({k: body.get(k) for k in ('model', 'max_tokens', 'reasoning')}))
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"needs": []}', 0.0002)]
    km.ask_json(m.KM_HEAR, 'ITEMS:\nitem 1: thing', [m.KM_LIGHT], 400)
    body = proxy.SENT[0][1] if proxy.SENT else {}
    check('L2: every other light call keeps the source\'s effort', (body.get('reasoning') or {}).get('effort') == m.HAIKU_EFFORT, str(body.get('reasoning')))
    ep = episode(m, items=3)
    km = ep.km_engine()
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"ask": [{"item": 1, "label": "colour", "hinted": false}]}', 0.0150)]
    km.ask_json(m.KM_PLAN.replace('COUNT', '3'), 'ITEMS:\nitem 1: thing', [m.KM_HEAVY, m.KM_LIGHT], m.KM_PLAN_TOKENS, cache=True)
    body = proxy.SENT[0][1] if proxy.SENT else {}
    check('rule 2a: where the loop fits too, the heavy model plans, as in the source (no reasoning field, its 3,500-token limit)', body.get('model') == m.KM_HEAVY
          and 'reasoning' not in body and body.get('max_tokens') == m.KM_PLAN_TOKENS, str({k: body.get(k) for k in ('model', 'max_tokens', 'reasoning')}))

    ep = episode(m)
    ep.cost = 0.0300
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"fits": {}, "open": [], "reason": "none"}', 0.0030)]
    ep.think([{'role': 'user', 'content': m.AUDIT + '\n\nREQUEST:\nx'}], [m.HEAVY, m.LIGHT], 3000)
    body = proxy.SENT[0][1] if proxy.SENT else {}
    check('L4: the light decline review is sent at effort "low" within the 8,000-token floor', body.get('model') == m.LIGHT
          and (body.get('reasoning') or {}).get('effort') == 'low' and body.get('max_tokens') == m.HAIKU_ROOM, str({k: body.get(k) for k in ('model', 'max_tokens', 'reasoning')}))
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": true}', 0.0005)]
    ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.LIGHT], 3000)
    body = proxy.SENT[0][1] if proxy.SENT else {}
    check('L4: the light cart judgment keeps the source\'s effort', (body.get('reasoning') or {}).get('effort') == m.HAIKU_EFFORT, str(body.get('reasoning')))
    ep = episode(m)
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"fits": {}, "open": [], "reason": "none"}', 0.0250)]
    ep.think([{'role': 'user', 'content': m.AUDIT + '\n\nREQUEST:\nx'}], [m.HEAVY, m.LIGHT], 3000)
    body = proxy.SENT[0][1] if proxy.SENT else {}
    check('L4: where the heavy review fits, the heavy model reviews, as in the source', body.get('model') == m.HEAVY and (body.get('reasoning') or {}).get('effort') != 'low',
          str({k: body.get(k) for k in ('model', 'reasoning')}))

    ep = episode(m)
    ep.cost = 0.0
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": true}', 0.0300)]
    proxy.SENT.clear()
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.HEAVY], 100)
    check('rule 2: a call that fits is sent and its cost is seen', out is not None and len(proxy.SENT) == 1 and ep.__dict__['spend_seen'][('judge', m.HEAVY)] == 0.0300)
    check('rule 2: the estimate is the larger of seen and prior', m._spend_guess(ep, 'judge', m.HEAVY) == 0.0300)
    proxy.SENT.clear()
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.HEAVY], 100)
    check('rule 3: a call that does not fit is not sent, and is marked as not made for cost', out is None and not proxy.SENT and ep.__dict__['spend_out'] is True)
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": true}', 0.0002)]
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.HEAVY, m.LIGHT], 100)
    check('rule 2: in a chain the next model that fits is used', out is not None and proxy.SENT[-1][1]['model'] == m.LIGHT and ep.__dict__['spend_model'] == m.LIGHT)

    ep = episode(m)
    ep.chat = [{'role': 'system', 'content': m.GUIDE}, {'role': 'user', 'content': 'go'}]
    ep.asked = True
    ep.cost = 0.0480
    proxy.SENT.clear()
    began = time.monotonic()
    ep.turns(m.LOOP_CALLS, m.SPEND_CEILING)
    took = time.monotonic() - began
    check('rule 3: a loop turn not admitted ends the loop at once, with no wait and no call', not proxy.SENT and took < 2.0 and ep.misses == 0,
          f'{took:.2f} s, misses {ep.misses}, loop calls {ep.loop_calls}')

    ep = episode(m)
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [refusal(proxy, 402, 'This request requires more credits, or fewer max_tokens. You requested up to 8000 tokens, but can only afford 3000.'),
                       reply(proxy, '{"ok": true}', 0.0005)]
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.LIGHT], 400)
    check('rule 6: "can only afford" gets one retry with fewer tokens', out is not None and len(proxy.SENT) == 2 and proxy.SENT[1][1]['max_tokens'] <= 3000 and not ep.no_credit,
          f"max_tokens {proxy.SENT[0][1]['max_tokens']} then {proxy.SENT[1][1]['max_tokens'] if len(proxy.SENT) > 1 else None}")
    ep = episode(m)
    proxy.SCRIPT[:] = [refusal(proxy, 402, 'Insufficient credits. Add more using https://example.invalid')]
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.LIGHT], 400)
    check('rule 6: a 402 "insufficient credits" ends model use', out is None and ep.no_credit)
    ep = episode(m)
    proxy.SCRIPT[:] = [refusal(proxy, 403, 'Key limit exceeded')]
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.LIGHT], 400)
    check('rule 6: a 403 "key limit exceeded" ends model use', out is None and ep.no_credit)
    ep = episode(m)
    ep.waited = 10 ** 6
    proxy.SCRIPT[:] = [refusal(proxy, 402, 'Payment reservation in flight, retry')]
    out = ep.think([{'role': 'user', 'content': m.CHECK + '\nx'}], [m.LIGHT], 400)
    check('rule 6: any other 402 is transient', out is None and not ep.no_credit)

    ep = episode(m)
    km = ep.km_engine()
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [refusal(proxy, 402, 'This request requires more credits, or fewer max_tokens. You requested up to 8000 tokens, but can only afford 2500.'),
                       reply(proxy, '{"needs": []}', 0.0002)]
    got = km.ask_json(m.KM_HEAR, 'ITEMS:\nitem 1: thing', [m.KM_LIGHT], 400)
    check('rule 6, interviewer: "can only afford" gets one retry with fewer tokens, not a spent key', got == {'needs': []} and not ep.no_credit and len(proxy.SENT) == 2
          and proxy.SENT[1][1]['max_tokens'] <= 2500, f"max_tokens {[b['max_tokens'] for _, b in proxy.SENT]}")
    ep = episode(m)
    km = ep.km_engine()
    proxy.SCRIPT[:] = [refusal(proxy, 402, 'Insufficient credits')]
    km.ask_json(m.KM_HEAR, 'ITEMS:\nitem 1: thing', [m.KM_LIGHT], 400)
    check('rule 6, interviewer: a 402 "insufficient credits" ends model use', ep.no_credit)
    ep = episode(m)
    km = ep.km_engine()
    km.cost = 0.0487
    proxy.SENT.clear()
    got = km.think([{'role': 'system', 'content': m.KM_HEAR}, {'role': 'user', 'content': 'x'}], [m.KM_LIGHT], 400)
    check('rule 2, interviewer: a call that does not fit is not sent', got is None and not proxy.SENT and ep.__dict__['spend_out'] is True)
    check('rule 1: one ledger for both engines', km.cost == ep.cost == 0.0487)

    ep = episode(m)
    ep.roles['ask'] = 'message_shopper'
    ep.msg_limit = 3
    km = ep.km_engine()
    km.cost = 0.0487
    proxy.SENT.clear()
    sent = km.send([(1, '', 'What colour would you like for the kettle?')])
    check('rule 3: a question is not sent when the reading of its reply would not fit', sent == [] and not proxy.SENT and ep.msg_used == 0)

    ep = episode(m)
    km = ep.km_engine()
    km.cost = 0.0487
    said = km.take_note(['The store says the kettle p-a is sold out for now, sorry.'])
    check('rule 3: a store note whose reading does not fit is not counted as missed', not ep.note_misses, f'returned {said!r}')

    def judged_episode():
        ep = episode(m)
        ep.brief = {'pick': 'any'}
        for ident, title in (('p-a', 'Steel kettle'), ('p-b', 'Glass kettle')):
            ep.rows[ident] = {'id': ident, 'title': title, 'price': 1000}
            ep.full[ident] = {'id': ident, 'title': title, 'price': 1000, 'facts': {'material': title.split()[0].lower()}}
        return ep

    ep = judged_episode()
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": false, "problems": ["the material is not glass"], "better": ["p-b"]}', 0.0120)]
    first = ep.check_cart(['p-a'])
    named_call = len(proxy.SENT)
    check('rule 5: a heavy review that turns a cart down names a better listing', first.startswith('A careful review says') and 'p-b' in first and named_call == 1
          and proxy.SENT[0][1]['model'] == m.HEAVY, first[:80])
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": true}', 0.0110)]
    judged = ep.check_cart(['p-b'])
    check('L3: where the heavy judgment fits, the named listing is judged again, by the heavy model, as in the source',
          judged == '' and len(proxy.SENT) == named_call + 1 and proxy.SENT[-1][1]['model'] == m.HEAVY, f'cost {ep.cost:.4f}')

    ep = judged_episode()
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": false, "problems": ["the material is not glass"], "better": ["p-b"]}', 0.0120)]
    ep.check_cart(['p-a'])
    named_call = len(proxy.SENT)
    ep.cost = 0.0310
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": false, "problems": ["light says no"], "better": []}', 0.0003)]
    kept = ep.check_cart(['p-b'])
    check('L3: where only the light judgment fits, the named listing is kept without another review', kept == '' and len(proxy.SENT) == named_call
          and ep.verdicts.get(ep.check_key(['p-b'])) is True)
    again = ep.check_cart(['p-a'])
    check('rule 5: the cart the heavy review turned down is turned down once more when it comes back unchanged', again.startswith('The careful review turned this same cart down') and len(proxy.SENT) == named_call)
    third = ep.check_cart(['p-a'])
    check('rule 5: after that it goes through as in the source', third == '' and len(proxy.SENT) == named_call)
    ep.version += 1
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": true}', 0.0100)]
    ep.check_cart(['p-b'])
    check('rule 5: after the requirements change, the named listing is reviewed again', len(proxy.SENT) == named_call + 1)

    ep = judged_episode()
    ep.cost = 0.0350
    proxy.SENT.clear()
    proxy.SCRIPT[:] = [reply(proxy, '{"ok": false, "problems": ["not glass"], "better": ["p-b"]}', 0.0004)]
    ep.check_cart(['p-a'])
    check('rule 5: a light review that turns a cart down sets nothing', proxy.SENT and proxy.SENT[0][1]['model'] == m.LIGHT
          and not ep.__dict__.get('heavy_named') and not ep.__dict__.get('heavy_held'))

    print(f'passed {sum(ok for _, ok in results)} of {len(results)}')


if __name__ == '__main__':
    main()
