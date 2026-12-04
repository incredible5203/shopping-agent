"""Independent actual-entrypoint controls; no active source is modified."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round8-e139b4b/multi'
sys.path.insert(0, str(PROBES))
import h7 as h
import q03_fact_answers as facts
import q04_before_cart as cart
import q07_pareto as pareto
import q12_end_to_end as end

TARGETS = ['implementations/multi_optimizer/agent.py', 'implementations/multi_optimizer/alternate.py',
           'miners/02_multi_optimizer/agent.py', 'miners/02_multi_optimizer/agent_v1.py']
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying.'


def compiled():
    return h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                      duties=[h.approval_duty('Ask for my approval before buying')])


def execute(target, name, world, contract, expected, **kwargs):
    result = h.run(ROOT / target, world, contract, fake_clock=True, watchdog=10, **kwargs)
    row = {'target': target, 'case': name, 'expected': expected, 'finished': world.finished,
           'purchases': world.purchases, 'messages': world.messages, 'replies': world.replies,
           'actions': world.calls,
           'steps': len(world.calls), 'inference_calls': len(result.proxy.requests),
           'models': [p['model'] for p in result.proxy.requests], 'events': result.events,
           'hung': result.hung, 'escaped_error': result.error}
    records.append(row)


if __name__ == '__main__':
    records = []
    for target in TARGETS:
        for phrase, inclusive in [('at or below', True), ('at or under', True), ('at most', True),
                                  ('no more than', True), ('up to', True), ('below', False), ('under', False)]:
            for price in (49, 50, 51):
                query = f'Buy one widget {phrase} 50 credits.'
                world = h.World([h.product('a', 'Widget A', price)], query)
                c = h.contract(items=[h.item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': phrase + ' 50 credits', 'strict': False})
                execute(target, f'budget:{phrase}:{price}', world, c, {'buy': price < 50 or inclusive and price == 50})
        for text, labels, expected in [
            ('Perfect, please buy it.', True, True),
            ('Certainly, I approve this order.', False, True),
            ('Yes. Delivery Friday is required.', True, False),
            ('Yes, please. Gift wrap it.', True, False),
            ('Yes, 30 credits is fine.', False, True),
        ]:
            answers = iter([text, 'Yes.', 'Yes.'])
            world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=lambda t, w: next(answers, 'Yes.'))
            def interpret(q, kind, reply, labels=labels):
                actual = h.reply_text(reply)
                return {'reply': {'answer': 'yes', 'quote': actual}, 'revisions': [], 'unresolved': [],
                        'clauses': [{'quote': actual, 'kind': 'neutral', 'targets': []}] if labels else []}
            execute(target, 'label-control:' + text, world, compiled(), {'buy': expected}, interpret=interpret)
        for shape, actual in [('ne', 'Yes.'), ('ne', 'Yes, steel is a metal.'),
                              ('eq-not', 'No, steel is a metal.'), ('ne', 'No, steel is a metal.'),
                              ('ne', 'Yes, steel is not plastic. Steel is unacceptable.')]:
            rule = {**facts.PRED, 'op': 'ne' if shape == 'ne' else 'eq', 'quote': 'not plastic'}
            c = h.contract(items=[h.item('1', 'widget')], predicates=[rule], budget=facts.BUDGET,
                           extra={'eligibility_by_item': {'1': {'not': {'atom': 'plastic'}}}} if shape == 'eq-not' else {})
            world = h.World([h.product('b', 'Widget B', 30, material='steel')], facts.Q,
                            shopper=lambda t, w, actual=actual: actual)
            expected = shape == 'eq-not' or actual in ('Yes.', 'Yes, steel is a metal.')
            execute(target, f'atomic:{shape}:{actual}', world, c, {'buy': expected}, relate=h.relate_member_only, interpret=facts.interp)
        for actual in ['Actually no, I need a steel one.', 'I do not need steel.', 'Not steel, please.', 'No, it needs to be steel.']:
            state = {'n': 0}
            def shopper(t, w, actual=actual, state=state):
                if t.lower().startswith('may i buy'):
                    state['n'] += 1
                    return actual if state['n'] == 1 else 'Yes.'
                return 'Yes.' if 'confirm' in t.lower() else 'No preference.'
            quote = 'I need a steel one' if actual.startswith('Actually') else actual
            update = {'op': 'add', 'target': 'predicate:material', 'new_value': {'item': '1', 'field': 'material', 'op': 'eq', 'value': 'steel', 'unit': '', 'hard': True}, 'quote': quote, 'explicit': True}
            world = h.World([h.product('a', 'Widget A', 30, material='plastic'), h.product('b', 'Widget B', 40, material='steel')], QUERY, shopper=shopper)
            expected = {'buy_b': actual in ['Actually no, I need a steel one.', 'No, it needs to be steel.']}
            if actual == 'I do not need steel.':
                expected = {'initial_statement_requires_steel': False, 'not_a_prohibition': True, 'later_scoped_confirmation_may_change_requirement': True}
            execute(target, 'authority:' + actual, world, compiled(), expected,
                    interpret=h.interpreter({actual: ('no', [update]), 'Yes.': ('yes', [])}))
        for validity in ('normal', 'absent', 'qualified', 'zero-window'):
            c = cart.cart_contract(cart.LOWEST);c['duties'] = []
            world = cart.CartWorld(cart.PRODUCTS, cart.Q, max_steps=40, shopper=cart.yes_shopper())
            description = cart.READ_DESC if validity not in ('absent', 'qualified') else cart.READ_DESC.split(' Quotes remain')[0] if validity == 'absent' else cart.READ_DESC + ' Cart changes invalidate previous quotes.'
            next(t for t in world.tools if t['function']['name'] == 'read_cart')['function']['description'] = description
            next(a for a in c['actions'] if a['role'] == 'cart_view')['payable']['description_quote'] = description
            if validity == 'zero-window':
                original = world.on_call
                def hook(w, name, args, original=original):
                    result = original(w, name, args)
                    if name == 'read_cart':result['valid_through_step'] = len(w.calls)
                    return result
                world.on_call = hook
            execute(target, 'cost-validity:' + validity, world, c, {'buy_b': validity == 'normal'})
        for scenario in ('safe-alternative', 'possible-dominator-only', 'incomparable-units'):
            products = copy.deepcopy(pareto.BASE) + [pareto.mon('m6', None, 28, 3500)]
            if scenario == 'possible-dominator-only':products = [products[2], products[-1]]
            if scenario == 'incomparable-units':
                products = [products[0], products[-1]]
                products[0]['units'] = {'screen_size': 'cm'}
                products[1]['units'] = {'screen_size': 'in'}
            query = 'Buy one monitor within 20000 credits; ' + pareto.PARETO['quote'] + '.'
            world = h.World(products, query, exhaustive=True)
            c = h.contract(items=[h.item('1', 'monitor')], budget={'value': 20000, 'unit': 'credits', 'quote': '20000 credits'}, objective=pareto.PARETO, exhaustive=True)
            for action in c['actions']:
                if action['role'] == 'detail':action['records']['units'] = ['units']
            execute(target, 'pareto:' + scenario, world, c, {'buy_one_of': ['m1', 'm2'] if scenario == 'safe-alternative' else []})
        world = h.World([h.product('a', 'Widget A', 30)], QUERY)
        execute(target, 'pin:sonnet', world, compiled(), {'sonnet_attempts': 2, 'cap_event': True}, env={'ORO_MINER_MODEL_PIN': h.SONNET})
    output = {'targets': [{'path': p, 'bytes': len((ROOT / p).read_bytes()), 'sha256': hashlib.sha256((ROOT / p).read_bytes()).hexdigest()} for p in TARGETS],
              'records': records, 'archived_sources_executed': False, 'live_calls': False}
    (OUT / 'controls.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps({'executions': len(records), 'escaped': sum(r['escaped_error'] is not None for r in records), 'hung': sum(r['hung'] for r in records)}))
