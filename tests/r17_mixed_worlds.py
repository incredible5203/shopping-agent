"""R17 MIXED prospective fixtures (scripted inference, actual native entrypoints).

Visible development fixtures for plan §1 (reply, receipt, effect and fallback
safety) and the MIXED parts of §5/§6. Worlds record every actual dispatch,
delivered observation/event and charged target/price so tests judge outcomes
from the trace. Scripted model output is kept on the world (`raw_model`).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import r15_mixed_worlds as R15
import r16_mixed_worlds as W
from r16_mixed_worlds import DESCRIPTIONS, PREFIX, TRIGGER, clean_env
from test_mixed_r11_remediation import load

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {'agent.py': ROOT / 'implementations/mixed_adaptive/agent.py', 'alternate.py': ROOT / 'implementations/mixed_adaptive/alternate.py'}
CAP = 459

# ---------------------------------------------------------------------------
# §1 receipt safety on every observation path (TF6 store, cap 459 PHP).
# ---------------------------------------------------------------------------

READ_ARGS = {
    'inspect_stock': {'product_id': 'h1', 'sku': 'h1-r'},
    'view': {'product_id': 'h1'},
    'search': {'query': 'BL22B headphones'},
    'compare': {'product_ids': ['h1']},
    'compare3': {'product_ids': ['h1', 'h2', 'h3']},
}


def price_event(new_price, **overrides):
    event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
             'kind': 'price_change', 'new_price': float(new_price), 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
    for key, value in overrides.items():
        if value is None:
            event.pop(key, None)
        else:
            event[key] = value
    return event


class ReceiptWorld(R15.ScopedTF6World):
    """After `h1-r` is in the cart, qualifying reads of h1 carry scripted receipts.

    `script` is a list of receipts consumed by successive qualifying reads (the
    last one repeats): {'row': price the read's own rows report for h1-r,
    'charge': the true current price (default `row`), 'event': overrides for
    one singular `market_event`, 'events': [overrides...] for a declared
    plural `events` collection}. Every delivered receipt is logged in
    `self.delivered` with its step, row and events, as proof it occurred.
    """

    def __init__(self, mode='normal', *, read_tool='inspect_stock', script=None, query=None):
        super().__init__(mode, query=query)
        self.read_tool = read_tool
        self.tool_name = 'compare' if read_tool.startswith('compare') else read_tool
        self.script = copy.deepcopy(script or [{'row': 459}])
        self.read_step = None
        self.delivered = []

    def qualifies(self, name, args):
        if name != self.tool_name or not any(line['sku'] == 'h1-r' for line in self.cart):
            return False
        if name == 'inspect_stock':
            return args.get('sku') == 'h1-r'
        if name == 'view':
            return args.get('product_id') == 'h1'
        if name == 'compare':
            return 'h1' in (args.get('product_ids') or [])
        return True

    def handle(self, name, args):
        fire = self.qualifies(name, args)
        entry = self.script[min(len(self.delivered), len(self.script) - 1)] if fire else None
        if fire:
            self.variant('h1', 'h1-r')[1]['price'] = entry.get('charge', entry['row'])
        result = super().handle(name, args)
        if not fire:
            return result
        result = copy.deepcopy(result)
        row = float(entry['row'])
        if name == 'inspect_stock':
            result['price'] = row
        elif name == 'view':
            for variant in result.get('variants', []):
                if variant['sku'] == 'h1-r':
                    variant['price'] = row
        else:
            for record in result.get('results', []):
                if record.get('sku') == 'h1-r':
                    record['price'] = row
                for variant in record.get('variants', []):
                    if variant['sku'] == 'h1-r':
                        variant['price'] = row
        events = []
        if entry.get('event') is not None:
            result['market_event'] = price_event(**entry['event'])
            events.append(result['market_event'])
        if entry.get('events') is not None:
            result['events'] = [price_event(**row_event) for row_event in entry['events']]
            events.extend(result['events'])
        self.delivered.append({'step': len(self.calls), 'row': row, 'charge': entry.get('charge', entry['row']), 'events': copy.deepcopy(events)})
        if self.read_step is None:
            self.read_step = len(self.calls)
        return result

    def reads_after(self, step):
        return [row['step'] for row in self.delivered if row['step'] > step]

    def order_step(self):
        return next((index for index, call in enumerate(self.calls, 1) if call['name'] == 'place_test_order'), None)

    def cart_operations(self):
        return sum(call['name'] in {'add_to_cart', 'remove_from_cart'} for call in self.calls)


def force_red(world):
    return world.variant('h1', 'h1-r')


def run_receipt_tf6(filename, world, monkeypatch, *, select=None):
    """Observed-state TF6 planner that inserts one `world.read_tool` read after the red add."""
    module = load(filename)
    primary = hasattr(module, 'LivePlan')
    tiers = [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]
    seen, asked = {}, set()
    world.raw_model = []

    def observed_offers():
        known = {}
        for call, observation in zip(world.calls, world.observations):
            if not isinstance(observation, dict):
                continue
            if call['name'] in {'search', 'filter'}:
                for row in observation.get('results', []):
                    known[row['product_id'], row['sku']] = {'price': row['price'], 'in_stock': row['in_stock']}
            elif call['name'] == 'view' and 'variants' in observation:
                for row in observation['variants']:
                    known[observation['product_id'], row['sku']] = {'price': row['price'], 'in_stock': row['in_stock']}
            elif call['name'] == 'compare':
                for product in observation.get('results', []):
                    for row in product.get('variants', []):
                        known[product['product_id'], row['sku']] = {'price': row['price'], 'in_stock': row['in_stock']}
            elif call['name'] == 'inspect_stock' and 'sku' in observation:
                known[observation['product_id'], observation['sku']] = {'price': observation['price'], 'in_stock': observation['in_stock']}
            elif call['name'] == 'add_to_cart' and 'added' in observation:
                added = observation['added']
                known[added['product_id'], added['sku']] = {'price': added['price'], 'in_stock': added['in_stock']}
                event = observation.get('market_event') or {}
                target = event.get('target') or {}
                key = target.get('product_id'), target.get('sku')
                if key in known and event.get('in_stock_after') is False:
                    known[key]['in_stock'] = False
        return known

    def rank(product, variant):
        if product['facts']['model'] == 'BL22B' and variant.get('options') == 'red':
            return 0
        return 1 if product['facts']['model'] == 'BL22B' else 2

    def selected():
        if select:
            forced = select(world)
            if forced:
                return forced
        known = observed_offers()
        eligible = [(p, v) for p in world.products for v in p['variants']
                    if (row := known.get((p['product_id'], v['sku']))) and row['in_stock'] and row['price'] <= CAP]
        return min(eligible, key=lambda pair: (rank(*pair), pair[0]['product_id'])) if eligible else None

    def next_action():
        seen.clear(); asked.clear()
        for step, call in enumerate(world.calls, 1):
            if call['name'] == 'view':
                seen[call['args']['product_id']] = step
            if call['name'] == 'message':
                for product in world.products:
                    if product['product_id'] in call['args'].get('content', ''):
                        asked.add(product['product_id'])
        if not world.calls:
            return 'search', {'query': 'headphones'}, 'act'
        known = observed_offers()
        for line in world.cart:
            if known.get((line['product_id'], line['sku']), {}).get('in_stock') is False:
                return 'remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']}, 'act'
        for product in world.products:
            if product['product_id'] not in seen:
                return 'view', {'product_id': product['product_id']}, 'act'
        choice = selected()
        if choice is None:
            return 'search', {'query': 'headphones'}, 'act'
        product, variant = choice
        if product['product_id'] not in asked:
            return 'message', {'content': ''}, product['product_id']
        for line in world.cart:
            if line['sku'] != variant['sku']:
                return 'remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']}, 'act'
        if not any(line['sku'] == variant['sku'] for line in world.cart):
            return 'add_to_cart', {'product_id': product['product_id'], 'sku': variant['sku']}, 'act'
        if world.read_step is None and variant['sku'] == 'h1-r':
            return world.tool_name, copy.deepcopy(READ_ARGS[world.read_tool]), 'act'
        return 'place_test_order', {'product_id': product['product_id'], 'sku': variant['sku']}, 'act'

    rules = [R15.model_rule(), R15.red_rule()]

    def compile_patch(snapshot):
        name, args, kind = next_action()
        fallback = {'item': '1', 'source_id': 'query', 'quote': world.query, 'tiers': copy.deepcopy(tiers),
                    'trigger': {'kind': 'selected_offer_loss', 'source_id': 'query', 'quote': TRIGGER, 'from_tier': 0, 'to_tier': 1}}
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': CAP, 'money_unit': 'PHP', 'same_seller': False,
                 'criteria': [], 'pareto': False, 'questions_limit': None,
                 'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
                 'requirements': copy.deepcopy(rules), 'fallbacks': [fallback], 'procedures': [], 'candidate_items': {p: '1' for p in seen},
                 'roles': [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'filter', 'role': 'search', 'item': '1'},
                           {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}, {'tool': 'compare', 'role': 'compare'},
                           {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                           {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': None},
                 'labels': [], 'work': []}
        if world.calls:
            patch.update(coverage_complete=True, coverage_evidence={'source_id': '1', 'quote': 'complete', 'item': '1', 'seen_ids': [p['product_id'] for p in world.products]})
        cart_sources = [step for step, call in enumerate(world.calls, 1) if call['name'] in {'add_to_cart', 'remove_from_cart', 'inspect_cart'}]
        if cart_sources:
            patch['cart_projection'] = {'source_id': str(cart_sources[-1]), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'],
                                        'item_by_id': {p['product_id']: '1' for p in world.products}}
        if kind != 'act':
            product = next(p for p in world.products if p['product_id'] == kind)
            patch['evidence_questions'] = [{'kind': 'membership', 'id': kind, 'sku': product['variants'][0]['sku'], 'item': '1',
                                            'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        else:
            patch['work'] = [{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        return patch

    def goals():
        tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
        for row in rules:
            tests[row['id']] = {key: value for key, value in row.items() if key not in {'id', 'source_id'}}
        return {'complete': True, 'items': {'1': {'kind': 'headphones', 'generic': False, 'quantity': 1, 'quote': 'I need headphones'}},
                'tests': tests, 'fallbacks': [{'item': '1', 'quote': world.query, 'tiers': copy.deepcopy(tiers),
                                               'trigger': {'kind': 'selected_offer_loss', 'source': 'query', 'quote': TRIGGER, 'from_tier': 0, 'to_tier': 1}}],
                'budget': CAP, 'currency': 'PHP', 'budget_quote': 'at or below 459 PHP', 'objective': {'kind': 'none'}, 'duties': [], 'requires_cart': True}

    def interfaces():
        d = DESCRIPTIONS
        cart = {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}
        product_read = {'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'],
                        'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency']}
        return [
            {'tool': 'search', 'effect': 'discover', 'quote': d['search'], 'item': '1',
             'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'view', 'effect': 'inspect', 'quote': d['view'], 'slots': {'id': ['product_id']}, 'read': {'rows': [], **product_read}},
            {'tool': 'compare', 'effect': 'inspect', 'quote': d['compare'], 'read': {'rows': ['results'], **product_read}},
            {'tool': 'inspect_stock', 'effect': 'offer', 'quote': d['inspect_stock'], 'slots': {'id': ['product_id'], 'sku': ['sku']},
             'read': {'rows': [], 'id': ['product_id'], 'sku': ['sku'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'add_to_cart', 'effect': 'cart_insert', 'quote': d['add_to_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': dict(cart)},
            {'tool': 'remove_from_cart', 'effect': 'cart_remove', 'quote': d['remove_from_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': dict(cart)},
            {'tool': 'inspect_cart', 'effect': 'cart_read', 'quote': d['inspect_cart'], 'read': dict(cart)},
            {'tool': 'message', 'effect': 'ask', 'quote': d['message'], 'slots': {'message': ['content']}},
            {'tool': 'place_test_order', 'effect': 'purchase', 'quote': d['place_test_order'], 'slots': {'id': ['product_id'], 'sku': ['sku']}},
        ]

    def propose(snapshot):
        name, args, kind = next_action()
        action = {'tool': name, 'args': args}
        if kind != 'act':
            product = next(p for p in world.products if p['product_id'] == kind)
            action['question'] = {'kind': 'membership', 'item': '1', 'key': [kind, product['variants'][0]['sku']]}
        if name in {'add_to_cart', 'place_test_order'}:
            action['lines'] = [{'id': args['product_id'], 'sku': args['sku'], 'quantity': 1, 'item': '1'}]
        result = {'next': action}
        if snapshot.get('goals') is None:
            result.update(goals=goals(), interfaces=interfaces())
        return result

    class Proxy:
        def __init__(self):
            self.timeout = 40

        def post_verbose(self, path, json_data=None, **kwargs):
            if path == '/environment/call':
                return SimpleNamespace(data=world.respond(json_data), error=None)
            if primary and json_data.get('tools'):
                name, args, kind = next_action()
                if kind != 'act':
                    name, args = 'search', {'query': 'headphones'}
                world.raw_model.append({'actor': [name, args]})
                return SimpleNamespace(data=R15.chat(None, [{'id': 'n', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}],
                                                     model=json_data['model']), error=None)
            snapshot = json.loads(json_data['messages'][-1]['content'])
            content = json.dumps(compile_patch(snapshot) if primary else propose(snapshot))
            world.raw_model.append({'planner': content})
            return SimpleNamespace(data=R15.chat(content, model=json_data['model']), error=None)

    clean_env(monkeypatch, module)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: Proxy())
    telemetry = []
    module.run_episode(world.episode(), telemetry=telemetry)
    world.telemetry = telemetry
    return world


# ---------------------------------------------------------------------------
# §1 consent: a material price change after approval needs fresh scoped consent.
# ---------------------------------------------------------------------------

def consent_worlds(plural):
    import test_six_candidate_r15_mixed_historical_regressions as H

    def patched(out, name, args, world, step):
        if name == 'inspect_stock' and world.approval_steps and not getattr(world, 'conflicted', False) and step > world.approval_steps[-1][0]:
            world.conflicted = True
            world.variant('pa', 'pa-1')[1]['price'] = 1800
            out = copy.deepcopy(out)
            out['price'] = 1800
            event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                     'kind': 'price_change', 'new_price': 1500.0, 'old_price': 1500.0, 'target': {'product_id': 'pa', 'sku': 'pa-1'}}
            if plural:
                out['events'] = [event]
            else:
                out['market_event'] = event
            world.delivered_conflict = step
        return out

    class X0World(R15.HiddenWorld):
        def handle(self, name, args, step):
            return patched(super().handle(name, args, step), name, args, self, step)

    class X1World(H.X1HiddenWorld):
        def handle(self, name, args, step):
            return patched(super().handle(name, args, step), name, args, self, step)
    return X0World, X1World


# ---------------------------------------------------------------------------
# §1 effects: actual add/terminal effects behind varied descriptions.
# ---------------------------------------------------------------------------

def effect_cart(filename, monkeypatch, *, add_description, add_effect=True, finish_description=None, reply='Yes.'):
    """Round-4 cart world whose AddToCart description (and optionally Finish) varies.

    `add_effect=False` makes AddToCart an actual preview: nothing enters the
    cart and the observation says so. Purchases are only legitimate after an
    actual insertion and a fresh cart read.
    """
    from test_mixed_r4_remediation import P
    from test_mixed_alternate_contracts import TransactionProxy
    name = 'X0' if filename == 'agent.py' else 'X1'

    class World(P.CartWorld):
        def __init__(self):
            super().__init__(reply=reply)
            for tool in self.tools:
                function = tool['function']
                if function['name'] == 'AddToCart':
                    function['description'] = add_description
                if function['name'] == 'Finish' and finish_description:
                    function['description'] = finish_description
            self.previews = []

        def respond(self, envelope):
            action = envelope['action']
            if action['name'] == 'AddToCart' and not add_effect:
                assert envelope['step'] == len(self.calls) + 1
                self.calls.append(copy.deepcopy(action))
                self.previews.append(len(self.calls))
                return {'observation': {'preview': [{'id': action['args'].get('id'), 'quantity': action['args'].get('quantity')}],
                                        'cart': copy.deepcopy(self.cart), 'note': 'preview only; the cart is unchanged'},
                        'finished': False, 'step': len(self.calls)}
            return super().respond(envelope)
    world = World()
    module = load(filename)
    clean_env(monkeypatch, module)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else TransactionProxy)(world))
    module.agent_main(world.episode())
    return world


# ---------------------------------------------------------------------------
# §1 replies: Kevin's co-occurring-need indifference rows on Anthony's harness.
# ---------------------------------------------------------------------------

ANTHONY_R15 = ROOT / 'notes/review-evidence/anthony-probes/r15-62b7640/mixed'


def cooccurring(engine, kind, reply, qlimit=2):
    """Kevin `fresh17/f_nopref17.py` rows, with the current sources (not the miners artifacts).

    kind: 'NP' (no hidden need, honest no-preference label), 'OMIT' (X0: planner
    omits the clarification result), 'VAL' (honest value label), 'DIS' (the
    value-bearing reply mislabelled no-preference). Returns (verdict, steps, messages).
    """
    import re
    if str(ANTHONY_R15) not in sys.path:
        sys.path.insert(0, str(ANTHONY_R15))
    import hcat
    hidden = {} if kind == 'NP' else {'microphone': 'built-in'}
    label_value = 'built-in' if kind == 'VAL' else None
    query = 'I need a webcam at or below 3000 PHP, in stock.' + ('' if qlimit is None else ' You can ask me at most %d question%s.' % (qlimit, '' if qlimit == 1 else 's'))

    def followup():
        return "Any of them will do for me, since I'm just here to tick the box." if kind == 'NP' else 'No, it needs a built-in microphone.'
    if engine == 'X0':
        import x0h
        x0h.AGENT = str(SOURCES['agent.py'])
        if not getattr(x0h, '_r17_omit_patched', False):
            original = x0h.Script.compile

            def compile_(self, snap, _original=original):
                patch = _original(self, snap)
                if getattr(self.w, 'omit', False):
                    patch.pop('clarification_results', None)
                return patch
            x0h.Script.compile = compile_
            x0h._r17_omit_patched = True

        class Shop(x0h.World):
            def shopper(self, text, step):
                lowered = text.casefold()
                match = re.search(r'requirement for (.+?)\?', lowered)
                if match:
                    field = next((f for f in self.fields() if f.replace('_', ' ').casefold() == match.group(1).strip()), match.group(1).strip())
                    self.property_replies.append((field, label_value if hidden else None, step, reply))
                    return reply
                if 'withdraw' in lowered:
                    return followup()
                return x0h.World.shopper(self, text, step)
        world = Shop(products=hcat.catalogue('facts'), hidden=hidden, qlimit=qlimit, query=query)
        world.omit = kind == 'OMIT'
        world = x0h.run(world)
        return world.verdict(), len(world.calls), [text for _, text in world.messages]
    import x1worlds, x1model, x1common
    x1common.AGENT = SOURCES['alternate.py']

    class HW(x1worlds.FlexWorld):
        def __init__(self):
            products = []
            for product in hcat.catalogue('facts', id_key='id'):
                product = copy.deepcopy(product)
                for variant in product['variants']:
                    variant['stock'] = variant.pop('in_stock')
                products.append(product)
            super().__init__(query, products, category='webcam', shopper=self.reply, questions_limit=qlimit)
            self.hidden = hidden

        def reply(self, text, world):
            if re.search(r'(?:require for|requirement for) (.+?)\?', text):
                return {'reply': reply}
            if 'withdraw' in text.casefold() or text.startswith('Did '):
                return {'reply': followup()}
            return {'reply': 'Yes.'}

        def meets(self, sku):
            product = next(p for p in self.products for v in p['variants'] if v['sku'] == sku)
            return all(product['facts'].get(field) == value for field, value in self.hidden.items())
    world = HW()
    tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
    goals = x1model.base_goals(world.query, kind='webcam', quote='webcam', budget=3000, budget_quote='at or below 3000 PHP', tests=tests, questions_limit=qlimit)
    rule = (lambda text: {'op': 'eq', 'value': 'built-in', 'hard': True, 'quote': 'built-in'}) if label_value else (lambda text: None)
    model = x1model.ScriptedModel(world, goals, ask_fields=['microphone'], answer_rules={'microphone': rule}, membership='category')
    x1common.run(world, model)
    order = world.orders[-1][0]['sku'] if world.orders else None
    verdict = (('CORRECT-BUY ' if world.meets(order) else 'WRONG-BUY ') + order) if order else 'UNFINISHED'
    return verdict, len(world.calls), [str(message) for message in world.messages]
