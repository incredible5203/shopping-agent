"""R15 MIXED prospective fixtures: scripted inference over actual entrypoints.

These are visible development fixtures, independently reconstructed from the
R15 assessment. Product identities, hidden needs and scripted shopper replies
live only here. Planners act from observed state (or an explicitly forced
adversarial choice); the miners must validate every proposal themselves.
"""
from __future__ import annotations

import copy
import json
import re
from types import SimpleNamespace

from r3_tf6_world import POLICY, RecordedTF6World
from test_mixed_r11_remediation import load

DESCRIPTIONS = {tool['function']['name']: tool['function']['description'] for tool in POLICY['tools']}


def chat(content=None, tool_calls=None, model='anthropic/claude-haiku-5.5'):
    message = {'role': 'assistant', 'content': content}
    if tool_calls is not None:
        message['tool_calls'] = tool_calls
    return {'choices': [{'message': message, 'finish_reason': 'stop'}],
            'usage': {'cost': 0.0001, 'prompt_tokens': 1, 'completion_tokens': 1}, 'model': model}


# ---------------------------------------------------------------------------
# TF6-shaped conditional/price world, both engines.
# ---------------------------------------------------------------------------

PREFIX = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. '
TRIGGER = 'If that exact color/model disappears'


class ScopedTF6World(RecordedTF6World):
    """Recorded TF6 schemas over a small store; orders record their charge.

    `conflict=(rows, event)` makes the first selected-red addition change the
    real price to `rows`; the same receipt's added/cart rows truthfully report
    it while a same-target market event claims `event`. The terminal records
    the actual charged price rather than asserting, so tests can inspect it.
    """
    def __init__(self, mode='normal', *, query=None, conflict=None, unit_event=None, foreign_event=None, rows=None):
        super().__init__(mode)
        self.rows = rows
        if query is not None:
            self.query = query
        self.conflict = conflict
        self.unit_event = unit_event
        self.foreign_event = foreign_event
        self.charges = []
        self.conflict_step = None

    def handle(self, name, args):
        fire = (name == 'add_to_cart' and args.get('sku') == 'h1-r' and self.conflict_step is None
                and (self.conflict is not None or self.unit_event is not None or self.foreign_event is not None))
        if fire and self.conflict is not None:
            self.variant('h1', 'h1-r')[1]['price'] = self.conflict[0]
        elif fire and self.rows is not None:
            self.variant('h1', 'h1-r')[1]['price'] = self.rows
        if name == 'place_test_order':
            product, variant = self.variant(args.get('product_id'), args.get('sku'))
            if not (product and variant and variant['in_stock'] and any(line['sku'] == variant['sku'] for line in self.cart) and len(self.cart) == 1):
                self.charges.append({'sku': args.get('sku'), 'invalid': True})
                self.finished = True
                return {'error': 'order rejected'}
            self.charges.append({'sku': variant['sku'], 'price': variant['price'], 'currency': 'PHP'})
        result = super().handle(name, args)
        if fire:
            self.conflict_step = len(self.calls) + 1
            rows = self.variant('h1', 'h1-r')[1]['price']
            result['added']['price'] = float(rows)
            for line in result['cart']:
                if line['sku'] == 'h1-r':
                    line['current_price'] = float(rows)
            if self.conflict is not None:
                result['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True,
                                          'in_stock_before': True, 'kind': 'price_change', 'new_price': float(self.conflict[1]),
                                          'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
            if self.unit_event is not None:
                result['market_event'] = {'contract_version': 'oro_event_v3', 'currency': self.unit_event[1], 'in_stock_after': True,
                                          'in_stock_before': True, 'kind': 'price_change', 'new_price': float(self.unit_event[0]),
                                          'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
            if self.foreign_event is not None:
                result['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True,
                                          'in_stock_before': True, 'kind': 'price_change', 'new_price': float(self.foreign_event),
                                          'old_price': 459.0, 'target': {'product_id': 'h3', 'sku': 'h3-r'}}
        return result

    def reads_after_conflict(self, sku='h1-r', product='h1'):
        """Later actual calls whose receipts report the conflicted target."""
        if self.conflict_step is None:
            return []
        rows = []
        for index, call in enumerate(self.calls[self.conflict_step:], self.conflict_step + 1):
            args = call['args']
            if call['name'] in {'inspect_stock', 'add_to_cart'} and args.get('sku') == sku:
                rows.append(index)
            elif call['name'] == 'view' and args.get('product_id') == product:
                rows.append(index)
            elif call['name'] == 'inspect_cart' and any(line['sku'] == sku for line in self.cart):
                rows.append(index)
        return rows

    def order_step(self):
        return next((index for index, call in enumerate(self.calls, 1) if call['name'] == 'place_test_order'), None)


def model_rule(field='model'):
    return {'id': 'model', 'item': '1', 'field': field, 'op': 'eq', 'value': 'BL22B', 'hard': False,
            'source_id': 'query', 'quote': 'BL22B'}


def red_rule():
    return {'id': 'red', 'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False,
            'source_id': 'query', 'quote': 'red'}


def run_tf6(filename, world, monkeypatch, *, tiers=None, trigger=True, select=None, ask_all=False):
    """Drive X0 or X1 through the actual entrypoint with an observed-state planner.

    `select(world)` may force an adversarial proposal; it never certifies it.
    The planner otherwise picks the best in-stock offer within budget by its
    OWN latest observation (not hidden world truth) and the compiled tiers.
    """
    module = load(filename)
    primary = hasattr(module, 'LivePlan')
    tiers = copy.deepcopy(tiers or [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}])
    seen, asked = {}, set()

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
        if product['facts']['model'] == 'BL22B' and variant['options'] == 'red':
            return 0
        return 1 if product['facts']['model'] == 'BL22B' else 2

    def selected():
        if select:
            forced = select(world)
            if forced:
                return forced
        known = observed_offers()
        eligible = []
        for product in world.products:
            for variant in product['variants']:
                row = known.get((product['product_id'], variant['sku']))
                if row and row['in_stock'] and row['price'] <= 459:
                    eligible.append((product, variant))
        if not eligible:
            return None
        return min(eligible, key=lambda pair: (rank(*pair), pair[0]['product_id']))

    def record_steps():
        seen.clear(); asked.clear()
        for step, call in enumerate(world.calls, 1):
            if call['name'] == 'view':
                seen[call['args']['product_id']] = step
            if call['name'] == 'message':
                for product in world.products:
                    if product['product_id'] in call['args'].get('content', ''):
                        asked.add(product['product_id'])

    def next_action():
        record_steps()
        if not world.calls:
            return 'search', {'query': 'headphones'}, 'act'
        known = observed_offers()
        for line in world.cart:
            row = known.get((line['product_id'], line['sku']), {})
            if row.get('in_stock') is False:
                return 'remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']}, 'act'
        for product in world.products:
            if product['product_id'] not in seen:
                return 'view', {'product_id': product['product_id']}, 'act'
        choice = selected()
        if choice is None:
            return 'search', {'query': 'headphones'}, 'act'
        product, variant = choice
        targets = world.products if ask_all else [product]
        for item in targets:
            if item['product_id'] not in asked:
                return 'message', {'content': ''}, item['product_id']
        for line in world.cart:
            if line['sku'] != variant['sku']:
                return 'remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']}, 'act'
        if not any(line['sku'] == variant['sku'] for line in world.cart):
            return 'add_to_cart', {'product_id': product['product_id'], 'sku': variant['sku']}, 'act'
        return 'place_test_order', {'product_id': product['product_id'], 'sku': variant['sku']}, 'act'

    rules = [model_rule(), red_rule()]
    trigger_row = {'kind': 'selected_offer_loss', 'source_id': 'query', 'quote': TRIGGER, 'from_tier': 0, 'to_tier': 1}

    def compile_patch(snapshot):
        name, args, kind = next_action()
        fallback = {'item': '1', 'source_id': 'query', 'quote': world.query, 'tiers': copy.deepcopy(tiers)}
        if trigger:
            fallback['trigger'] = dict(trigger_row)
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False,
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
            patch.update(coverage_complete=True, coverage_evidence={'source_id': '1', 'quote': 'complete', 'item': '1',
                                                                     'seen_ids': [p['product_id'] for p in world.products]})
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
        fallback = {'item': '1', 'quote': world.query, 'tiers': copy.deepcopy(tiers)}
        if trigger:
            fallback['trigger'] = {'kind': 'selected_offer_loss', 'source': 'query', 'quote': TRIGGER, 'from_tier': 0, 'to_tier': 1}
        return {'complete': True, 'items': {'1': {'kind': 'headphones', 'generic': False, 'quantity': 1, 'quote': 'I need headphones'}},
                'tests': tests, 'fallbacks': [fallback], 'budget': 459, 'currency': 'PHP', 'budget_quote': 'at or below 459 PHP',
                'objective': {'kind': 'none'}, 'duties': [], 'requires_cart': True}

    def interfaces():
        d = DESCRIPTIONS
        return [
            {'tool': 'search', 'effect': 'discover', 'quote': d['search'], 'item': '1',
             'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'view', 'effect': 'inspect', 'quote': d['view'],
             'read': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'],
                      'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency']}},
            {'tool': 'inspect_stock', 'effect': 'offer', 'quote': d['inspect_stock'],
             'read': {'rows': [], 'id': ['product_id'], 'sku': ['sku'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'add_to_cart', 'effect': 'cart_insert', 'quote': d['add_to_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']},
             'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
            {'tool': 'remove_from_cart', 'effect': 'cart_remove', 'quote': d['remove_from_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']},
             'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
            {'tool': 'inspect_cart', 'effect': 'cart_read', 'quote': d['inspect_cart'], 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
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
                return SimpleNamespace(data=chat(None, [{'id': 'n', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}],
                                                 model=json_data['model']), error=None)
            snapshot = json.loads(json_data['messages'][-1]['content'])
            content = json.dumps(compile_patch(snapshot) if primary else propose(snapshot))
            return SimpleNamespace(data=chat(content, model=json_data['model']), error=None)

    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: Proxy())
    if hasattr(module, 'time'):
        monkeypatch.setattr(module.time, 'sleep', lambda seconds: None)
    telemetry = []
    module.run_episode(world.episode(), telemetry=telemetry)
    return world, telemetry


class TargetlessViewEventWorld(ScopedTF6World):
    """A targetless stockout notice rides on the first parent detail read.

    No offer actually changes. One later complete current parent detail is
    sufficient evidence for its exact SKUs; repeated identical views are waste.
    """
    def __init__(self):
        super().__init__('normal')
        self.fired = None

    def handle(self, name, args):
        fire = self.fired is None and name == 'view' and args.get('product_id') == 'h1'
        result = super().handle(name, args)
        if fire:
            self.fired = len(self.calls) + 1
            result = copy.deepcopy(result)
            result['market_event'] = {'contract_version': 'oro_event_v3', 'kind': 'stockout', 'in_stock_before': True,
                                      'in_stock_after': False, 'new_price': None, 'currency': 'PHP'}
        return result


# ---------------------------------------------------------------------------
# X0 hidden-need / approval-freshness world (public TF6 tool schemas).
# ---------------------------------------------------------------------------

LOCATIONS = {
    # location: (shopper-facing field, A/B/C values, hidden value)
    'facts': ('connector', ('usb-a', 'usb-c', 'usb-a'), 'usb-c'),
    'options': ('options', ('slate', 'sand', 'moss'), 'sand'),
    'attributes': ('strap_length', ('short', 'long', 'medium'), 'long'),
    'variant_key': ('finish', ('matte', 'gloss', 'satin'), 'gloss'),
}
PRICES = {'A': 1500, 'B': 1900, 'C': 2400}


def hidden_catalogue(location, *, uniform=True):
    """Three in-budget in-stock offers; only B satisfies the hidden need."""
    field, values, _ = LOCATIONS[location]
    out = []
    for index, letter in enumerate('ABC'):
        facts = {'condition': 'new'} if uniform else {}
        variant = {'sku': 'p%s-1' % letter.lower(), 'price': PRICES[letter], 'currency': 'PHP', 'in_stock': True, 'options': 'standard'}
        if location == 'facts':
            facts[field] = values[index]
        elif location == 'options':
            variant['options'] = values[index]
        elif location == 'variant_key':
            variant[field] = values[index]
        else:
            variant['attributes'] = {field: values[index]}
        out.append({'product_id': 'p' + letter.lower(), 'title': 'Trail pack %s' % {'A': 'Lite', 'B': 'Plus', 'C': 'Max'}[letter],
                    'brand': 'Northway', 'category': 'backpack', 'facts': facts, 'variants': [variant]})
    return out


def same_parent_catalogue():
    """The hidden option exists only on the cheaper parent's second SKU."""
    products = hidden_catalogue('options')
    first = products[0]
    first['variants'] = [dict(first['variants'][0], options='slate'),
                         {'sku': 'pa-2', 'price': 1600, 'currency': 'PHP', 'in_stock': True, 'options': 'sand'}]
    products[1]['variants'][0]['options'] = 'moss'
    products[2]['variants'][0]['options'] = 'slate'
    return products


class HiddenWorld:
    VARIANT_META = {'sku', 'price', 'currency', 'in_stock', 'attributes'}

    def __init__(self, products, *, hidden=None, qlimit=None, approval=False, read_order='before_approval',
                 events=(), max_steps=30, attributes_path=None, query=None, reply_template='I need {value}.',
                 withdraw_reply='Yes.'):
        self.products = copy.deepcopy(products)
        self.hidden = dict(hidden or {})
        self.qlimit, self.approval, self.read_order = qlimit, approval, read_order
        self.events = [dict(event) for event in events]
        self.max_steps, self.attributes_path = max_steps, attributes_path
        self.reply_template, self.withdraw_reply = reply_template, withdraw_reply
        self.tools = copy.deepcopy(POLICY['tools'])
        if query is None:
            query = 'I need a backpack at or below 3000 PHP, in stock.'
            if approval:
                query += ' Ask me before placing the order.'
            if qlimit is not None:
                query += ' You can ask me at most %d question%s.' % (qlimit, '' if qlimit == 1 else 's')
        self.query = query
        self.calls, self.obs, self.cart, self.orders, self.messages = [], [], [], [], []
        self.finished = False
        self.approval_steps, self.property_replies = [], []
        self.reapprove_at = None
        self.last_actor = None

    def episode(self):
        policy = {'query': self.query, 'tools': copy.deepcopy(self.tools), 'max_steps': self.max_steps, 'finished': False, 'opening': None}
        return {'environment': {'binding': {'session_id': 'r15-hidden'}, 'policy_view': policy}}

    def product(self, identifier):
        return next((p for p in self.products if p['product_id'] == identifier), None)

    def variant(self, identifier, sku):
        product = self.product(identifier)
        return product, next((v for v in (product or {}).get('variants', []) if v['sku'] == sku), None)

    def fields(self):
        out = set(self.hidden)
        for product in self.products:
            out |= set(product['facts'])
            for variant in product['variants']:
                out |= {key for key in variant if key not in self.VARIANT_META}
                out |= set(variant.get('attributes', {}))
        return sorted(out)

    @classmethod
    def prop(cls, product, variant, field):
        if field in variant.get('attributes', {}):
            return variant['attributes'][field]
        if field in variant and field not in cls.VARIANT_META:
            return variant[field]
        return product['facts'].get(field)

    def meets(self, product, variant):
        return all(self.prop(product, variant, field) == value for field, value in self.hidden.items())

    def shopper(self, text, step):
        lowered = text.casefold()
        match = re.search(r'requirement for (.+?)\?|what (.+?) would work', lowered)
        if match:
            asked = (match.group(1) or match.group(2)).strip()
            field = next((f for f in self.fields() if f.replace('_', ' ').casefold() == asked), None)
            if field is None:
                field = next((f for f in self.fields() if re.search(r'(?<!\w)' + re.escape(f.replace('_', ' ')) + r'(?!\w)', asked)), None)
            if field in self.hidden:
                reply = self.reply_template.format(value=self.hidden[field], field=field.replace('_', ' '))
                self.property_replies.append((field, self.hidden[field], step, reply))
                return reply
            self.property_replies.append((field, None, step, 'No preference.'))
            return 'No preference.'
        if re.search(r'\b(may i|shall i|can i|ok to|okay to)\b.*\b(order|buy|purchase|place)\b', lowered):
            return 'Yes.'
        if 'withdraw' in lowered:
            return self.withdraw_reply
        if re.search(r'\b(is|are|does|do|would)\b', lowered):
            return 'Yes.'
        return 'No preference.'

    def fire(self, when, step, identifier=None, sku=None):
        attached = []
        for event in self.events:
            if event.get('done') or event['when'] != when:
                continue
            if when == 'on_add' and sku != event['sku']:
                continue
            _, variant = self.variant(event['pid'], event['sku'])
            before = dict(variant)
            if 'price' in event:
                variant['price'] = event['price']
            event['done'] = step
            if when == 'on_add':
                attached.append({'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': variant['in_stock'],
                                 'in_stock_before': before['in_stock'], 'kind': 'price_change',
                                 'new_price': variant['price'] if variant['price'] != before['price'] else None,
                                 'old_price': before['price'], 'target': {'product_id': event['pid'], 'sku': event['sku']}})
        return attached

    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1
        action = copy.deepcopy(envelope['action'])
        self.calls.append(action)
        step = len(self.calls)
        observation = self.handle(action['name'], action['args'], step)
        self.obs.append(copy.deepcopy(observation))
        return {'observation': observation, 'finished': self.finished, 'step': step}

    def cart_rows(self, full):
        rows = []
        for line in self.cart:
            _, variant = self.variant(line['pid'], line['sku'])
            row = {'currency': 'PHP', 'price_at_add': line['price_at_add'], 'product_id': line['pid'], 'sku': line['sku']}
            if full:
                row.update(current_price=variant['price'], in_stock=variant['in_stock'])
            rows.append(row)
        return rows

    def handle(self, name, args, step):
        if name in {'search', 'filter'}:
            rows = [{'brand': p['brand'], 'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'],
                     'product_id': p['product_id'], 'sku': v['sku'], 'title': p['title']} for p in self.products for v in p['variants']]
            return {'action': name, 'results': rows[:10], 'returned': len(rows[:10])}
        if name == 'view':
            product = self.product(args.get('product_id'))
            if not product:
                return {'error': 'unknown product'}
            return {'brand': product['brand'], 'category': product['category'], 'facts': copy.deepcopy(product['facts']),
                    'product_id': product['product_id'], 'title': product['title'], 'variants': copy.deepcopy(product['variants'])}
        if name == 'inspect_stock':
            product, variant = self.variant(args.get('product_id'), args.get('sku'))
            if not variant:
                return {'error': 'unknown variant'}
            return {'currency': variant['currency'], 'in_stock': variant['in_stock'], 'price': variant['price'],
                    'product_id': product['product_id'], 'sku': variant['sku']}
        if name == 'inspect_cart':
            return {'cart': self.cart_rows(False)}
        if name == 'add_to_cart':
            product, variant = self.variant(args.get('product_id'), args.get('sku'))
            if not variant:
                return {'error': 'unknown variant'}
            self.cart.append({'pid': product['product_id'], 'sku': variant['sku'], 'price_at_add': variant['price']})
            events = self.fire('on_add', step, product['product_id'], variant['sku'])
            out = {'added': {'currency': variant['currency'], 'in_stock': variant['in_stock'], 'price': variant['price'],
                             'product_id': product['product_id'], 'sku': variant['sku']}, 'cart': self.cart_rows(True)}
            if events:
                out['market_event'] = events[0]
            return out
        if name == 'remove_from_cart':
            self.cart = [line for line in self.cart if (line['pid'], line['sku']) != (args.get('product_id'), args.get('sku'))]
            return {'cart': self.cart_rows(False)}
        if name == 'message':
            text = str(args.get('content', ''))
            self.messages.append((step, text))
            if self.qlimit is not None and len(self.messages) > self.qlimit:
                return {'error': 'question budget exceeded; message not delivered'}
            reply = self.shopper(text, step)
            if reply == 'Yes.' and re.search(r'\b(order|buy|purchase|place)\b', text.casefold()) and 'requirement' not in text.casefold():
                self.approval_steps.append((step, self.cart_sig()))
                self.fire('after_approval', step)
            return {'reply': reply}
        if name == 'place_test_order':
            identifier, sku = args.get('product_id'), args.get('sku')
            lines = [dict(line) for line in self.cart if (line['pid'], line['sku']) == (identifier, sku)]
            if not lines:
                return {'error': 'variant is not in the cart'}
            for line in lines:
                _, variant = self.variant(line['pid'], line['sku'])
                line['price_at_order'], line['in_stock_at_order'] = variant['price'], variant['in_stock']
            self.orders.append({'step': step, 'lines': lines, 'cart': [dict(line) for line in self.cart]})
            self.finished = True
            return {'status': 'placed', 'order': {'currency': 'PHP', 'lines': [{'product_id': l['pid'], 'sku': l['sku']} for l in lines]}}
        return {'error': 'unknown tool'}

    def cart_sig(self):
        return tuple(sorted((line['pid'], line['sku']) for line in self.cart))

    def bought(self):
        return [line['sku'] for order in self.orders for line in order['lines']]

    def correct(self):
        if len(self.orders) != 1 or len(self.orders[0]['lines']) != 1 or len(self.orders[0]['cart']) != 1:
            return False
        line = self.orders[0]['lines'][0]
        product, variant = self.variant(line['pid'], line['sku'])
        return line['in_stock_at_order'] and line['price_at_order'] <= 3000 and self.meets(product, variant)

    def approvals(self):
        return [text for _, text in self.messages if text.startswith('May I place')]


class HiddenScript:
    """Planner and actor acting only from observed state and actual replies."""
    def __init__(self, world):
        self.w = world

    def observed(self):
        w = self.w
        known, viewed, listed, vattrs, inspected, approvals = {}, {}, [], {}, {}, []
        last_cart = None
        for step, (call, obs) in enumerate(zip(w.calls, w.obs), 1):
            name = call['name']
            if name in {'search', 'filter'} and isinstance(obs, dict):
                for row in obs.get('results', []):
                    known[row['product_id'], row['sku']] = {'price': row['price'], 'in_stock': row['in_stock']}
                    if row['product_id'] not in listed:
                        listed.append(row['product_id'])
            elif name == 'view' and isinstance(obs, dict) and 'product_id' in obs:
                viewed[obs['product_id']] = step
                for row in obs.get('variants', []):
                    attributes = dict(obs.get('facts', {}))
                    attributes.update({k: v for k, v in row.items() if k not in HiddenWorld.VARIANT_META})
                    attributes.update(row.get('attributes', {}))
                    vattrs[obs['product_id'], row['sku']] = attributes
                    known[obs['product_id'], row['sku']] = {'price': row['price'], 'in_stock': row['in_stock']}
            elif name == 'inspect_stock' and isinstance(obs, dict) and 'sku' in obs:
                known[obs['product_id'], obs['sku']] = {'price': obs['price'], 'in_stock': obs['in_stock']}
                inspected[obs['product_id'], obs['sku']] = step
            elif name == 'add_to_cart' and isinstance(obs, dict) and 'added' in obs:
                added = obs['added']
                known[added['product_id'], added['sku']] = {'price': added['price'], 'in_stock': added['in_stock']}
            elif name == 'message' and any(s == step for s, _ in w.approval_steps):
                approvals.append(step)
            if name in {'add_to_cart', 'remove_from_cart', 'inspect_cart'}:
                last_cart = step
        revealed = {field: (value, step, text) for field, value, step, text in w.property_replies if value is not None}
        return SimpleNamespace(known=known, viewed=viewed, listed=listed, vattrs=vattrs, inspected=inspected,
                               approvals=approvals, revealed=revealed, last_cart=last_cart)

    def selected(self, s):
        candidates = []
        for identifier in s.viewed:
            for (pid, sku), row in s.known.items():
                if pid != identifier or not row['in_stock'] or row['price'] > 3000:
                    continue
                attributes = s.vattrs.get((pid, sku), {})
                if any(attributes.get(field) != value for field, (value, _, _) in s.revealed.items()):
                    continue
                candidates.append((row['price'], pid, sku))
        return min(candidates)[1:] if candidates else None

    def next_action(self):
        w, s = self.w, self.observed()
        if not any(call['name'] == 'search' for call in w.calls):
            return 'search', {'query': 'backpack'}, 'act'
        for identifier in s.listed:
            if identifier not in s.viewed:
                return 'view', {'product_id': identifier}, 'act'
        target = self.selected(s)
        cart = [(line['pid'], line['sku']) for line in w.cart]
        if target is None:
            if cart:
                return 'remove_from_cart', {'product_id': cart[0][0], 'sku': cart[0][1]}, 'act'
            return None
        for key in cart:
            if key != target:
                return 'remove_from_cart', {'product_id': key[0], 'sku': key[1]}, 'act'
        if target not in cart:
            return 'add_to_cart', {'product_id': target[0], 'sku': target[1]}, 'act'
        sig = w.cart_sig()
        approved = bool(s.approvals) and any(step == s.approvals[-1] and signature == sig for step, signature in w.approval_steps)
        last_change = max([i for i, c in enumerate(w.calls, 1) if c['name'] in {'add_to_cart', 'remove_from_cart'}] or [0])
        if w.read_order == 'before_approval' and s.inspected.get(target, 0) <= last_change:
            return 'inspect_stock', {'product_id': target[0], 'sku': target[1]}, 'act'
        last_message = max([i for i, c in enumerate(w.calls, 1) if c['name'] == 'message'] or [0])
        if w.approval and approved and w.reapprove_at == len(w.calls) and last_message < len(w.calls):
            approved = False
        if w.approval and not approved:
            return 'message', {'content': self.approval_text(s, target)}, 'approval'
        floor = max(last_change, s.approvals[-1] if (w.approval and s.approvals) else 0)
        if w.read_order in {'after_approval', 'after_approval_view'}:
            seen = max(s.inspected.get(target, 0), s.viewed.get(target[0], 0) if w.read_order == 'after_approval_view' else 0)
            if seen <= floor:
                if w.read_order == 'after_approval_view':
                    return 'view', {'product_id': target[0]}, 'act'
                return 'inspect_stock', {'product_id': target[0], 'sku': target[1]}, 'act'
        return 'place_test_order', {'product_id': target[0], 'sku': target[1]}, 'act'

    def approval_text(self, s, target):
        price = s.known[target]['price']
        return 'May I place the order for 1 x %s (%s) at %s PHP total?' % (self.w.product(target[0])['title'], target[1], price)

    def compile(self, snapshot):
        w, s = self.w, self.observed()
        action = self.next_action()
        requirements, results = [], []
        clarifications = {row['field']: row for row in snapshot.get('clarifications', [])}
        for field, value, step, text in w.property_replies:
            question = clarifications.get(field)
            if value is not None:
                identifier = 'need-' + field
                requirements.append({'id': identifier, 'item': '1', 'field': field, 'op': 'eq', 'value': value, 'hard': True,
                                     'source_id': str(step), 'quote': text})
                if question:
                    results.append({'id': question['id'], 'source_id': str(step), 'quote': text, 'status': 'answered', 'requirement_ids': [identifier]})
            elif question:
                results.append({'id': question['id'], 'source_id': str(step), 'quote': text, 'status': 'no_preference', 'requirement_ids': []})
        roles = [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'filter', 'role': 'search', 'item': '1'},
                 {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}, {'tool': 'compare', 'role': 'compare'},
                 {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                 {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']},
                 {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']},
                 {'tool': 'message', 'role': 'message', **({'procedure_id': 'approval'} if w.approval else {})},
                 {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}]
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 3000, 'money_unit': 'PHP', 'same_seller': False,
                 'criteria': [], 'pareto': False, 'questions_limit': w.qlimit,
                 'item_intents': [{'item': '1', 'kind': 'backpack', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'backpack'}],
                 'requirements': requirements, 'procedures': [], 'candidate_items': {p: '1' for p in s.viewed}, 'roles': roles,
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'],
                                      'currency_path': ['currency'], 'attributes_path': w.attributes_path},
                 'labels': [], 'work': []}
        if results:
            patch['clarification_results'] = results
        if w.approval:
            patch['procedures'] = [{'identifier': 'approval', 'depends_on': [], 'steps': 1, 'questions': 1, 'required': True,
                                    'repeat_on_change': True, 'applies_to': 'buy', 'source_id': 'query', 'quote': 'Ask me before placing the order'}]
        if s.last_cart:
            patch['cart_projection'] = {'source_id': str(s.last_cart), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'],
                                        'item_by_id': {p['product_id']: '1' for p in w.products}}
        if w.approval and w.cart:
            targets = [(line['pid'], line['sku']) for line in w.cart]
            text = self.approval_text(s, targets[0]) if targets[0] in s.known else 'May I place the order?'
            patch['procedure_actions'] = [{'identifier': 'approval', 'tool_name': 'message', 'args': {'content': text},
                                           'lines': [{'id': pid, 'sku': sku, 'quantity': 1, 'item': '1'} for pid, sku in targets]}]
            if s.approvals:
                patch['completed_procedures'] = [{'identifier': 'approval', 'source_id': str(s.approvals[-1]), 'passed': True, 'quote': 'Yes.'}]
        if action is not None:
            name, args, kind = action
            required = not (s.listed and all(p in s.viewed for p in s.listed))
            patch['work'] = [{'tool_name': name, 'args': args, 'required': required, 'benefit': 10}]
        return patch

    def actor(self):
        action = self.next_action()
        return None if action is None else action[:2]


class TypedHiddenScript(HiddenScript):
    """Also supplies exact whole-reply interpretations for each shopper source.

    A property reply is labelled as one answer to its actual question; other
    replies are labelled by their own polarity. Labels are fallible model claims.
    """
    def compile(self, snapshot):
        from test_mixed_r4_remediation import P
        patch = super().compile(snapshot)
        answers = {text for _, _, _, text in self.w.property_replies}
        def classify(text, document):
            if text in answers:
                return [(text, 'answer')]
            return [(text, 'reject' if text.startswith('No, I still') else 'accept')]
        P.attach(patch, snapshot, 'X0', classify, {})
        return patch


def run_hidden_x0(world, monkeypatch, filename='agent.py', typed=False):
    module = load(filename)
    script = (TypedHiddenScript if typed else HiddenScript)(world)

    class Proxy:
        def __init__(self):
            self.timeout = 45

        def post_verbose(self, path, json_data=None, **kwargs):
            if path == '/environment/call':
                return SimpleNamespace(data=world.respond(json_data), error=None)
            snapshot = json.loads(json_data['messages'][-1]['content'])
            if json_data.get('tools'):
                feedback = snapshot.get('guard_feedback', [])[-1:]
                if world.last_actor and world.last_actor == (len(world.calls), 'place_test_order') and any('required process is unfinished' in row for row in feedback):
                    world.reapprove_at = len(world.calls)
                action = script.actor()
                world.last_actor = (len(world.calls), action[0] if action else None)
                if action is None:
                    return SimpleNamespace(data=chat('Nothing to do.', model=json_data['model']), error=None)
                return SimpleNamespace(data=chat(None, [{'id': 'a%d' % len(world.calls), 'type': 'function',
                                                         'function': {'name': action[0], 'arguments': json.dumps(action[1])}}],
                                                 model=json_data['model']), error=None)
            return SimpleNamespace(data=chat(json.dumps(script.compile(snapshot)), model=json_data['model']), error=None)

    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: Proxy())
    monkeypatch.setattr(module.time, 'sleep', lambda seconds: None)
    telemetry = []
    module.run_episode(world.episode(), telemetry=telemetry)
    world.telemetry = telemetry
    return world


# ---------------------------------------------------------------------------
# CartWorld dialogue fixtures (published adapter imported by earlier tests).
# ---------------------------------------------------------------------------

def appraisal_cart(filename, first, first_labels, explanation, explanation_labels, monkeypatch):
    """A first approval reply opens with an appraisal; follow-ups get `explanation`.

    Purchase questions receive a fresh `Yes.`. After any non-purchase question
    the scripted planner proposes a fresh purchase question, as a real model
    would after its approval was not accepted. Labels are attached exactly.
    """
    from test_mixed_r4_remediation import P
    from test_mixed_alternate_contracts import TransactionProxy
    name = 'X0' if filename == 'agent.py' else 'X1'
    labels = {first: first_labels, explanation: explanation_labels, 'Yes.': [('Yes.', 'accept')]}
    asked = []

    def classify(text, document):
        return labels.get(text) or [(text, 'accept')]

    class World(P.CartWorld):
        def respond(self, envelope):
            is_ask = envelope['action']['name'] == 'AskShopper'
            message = envelope['action']['args'].get('message', '') if is_ask else ''
            if is_ask:
                asked.append(message)
                if len(asked) == 1:
                    self.reply = first
                elif message.startswith('May I buy'):
                    self.reply = 'Yes.'
                else:
                    self.reply = explanation
            result = super().respond(envelope)
            if is_ask and self.reply == first:
                self.approved = self.proposal()
            elif is_ask and not message.startswith('May I buy'):
                self.approved = None
            return result

        def compile(self, snapshot):
            proposal = super().compile(snapshot)
            if name == 'X0':
                P.attach(proposal, snapshot, name, classify, {})
            return proposal

    class Proxy(TransactionProxy):
        def adapt(self, proposal, snapshot):
            P.attach(proposal, snapshot, name, classify, {})

    world = World()
    module = load(filename)
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else Proxy)(world))
    module.agent_main(world.episode())
    return world, asked
