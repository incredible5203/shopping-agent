"""R16 MIXED prospective fixtures over actual native entrypoints (scripted inference).

Visible development fixtures reconstructed from the R16 assessment and reviews.
Product identities, scripted shopper replies and labels live only here. Model
labels are fallible claims that the miners must validate; worlds record actual
dispatches, charged target/SKU/price and dialogue so tests judge outcomes.
"""
from __future__ import annotations

import copy
import json
import re
from types import SimpleNamespace

from r3_tf6_world import POLICY, RecordedTF6World
from test_mixed_r11_remediation import load
import r15_mixed_worlds as R15

DESCRIPTIONS = {tool['function']['name']: tool['function']['description'] for tool in POLICY['tools']}
PREFIX = R15.PREFIX
TRIGGER = R15.TRIGGER


def clean_env(monkeypatch, module):
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    if hasattr(module, 'time'):
        monkeypatch.setattr(module.time, 'sleep', lambda seconds: None)


# ---------------------------------------------------------------------------
# W01/W06: TF6-shaped worlds with a price contradiction on a NON-cart read.
# ---------------------------------------------------------------------------

class ReadConflictWorld(R15.ScopedTF6World):
    """After `h1-r` is in the cart, the first `read_tool` read of h1 carries the receipt.

    `rows` is the actual current price reported by that read's own rows (and
    really charged). `event` optionally adds a same-receipt market event:
    a dict of overrides on a same-target `price_change` event, or None.
    """
    def __init__(self, mode='normal', *, read_tool='inspect_stock', rows=470, event=None, query=None):
        super().__init__(mode, query=query)
        self.read_tool, self.read_rows, self.read_event = read_tool, rows, event
        self.read_step = None

    def handle(self, name, args):
        fire = (self.read_step is None and name == self.read_tool and args.get('product_id') == 'h1'
                and any(line['sku'] == 'h1-r' for line in self.cart))
        if fire:
            self.variant('h1', 'h1-r')[1]['price'] = self.read_rows
        result = super().handle(name, args)
        if fire:
            self.read_step = len(self.calls)
            result = copy.deepcopy(result)
            if name == 'inspect_stock':
                result['price'] = float(self.read_rows)
            else:
                for variant in result.get('variants', []):
                    if variant['sku'] == 'h1-r':
                        variant['price'] = float(self.read_rows)
            if self.read_event is not None:
                event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                         'kind': 'price_change', 'new_price': 430.0, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
                for key, value in self.read_event.items():
                    if value is None:
                        event.pop(key, None)
                    else:
                        event[key] = value
                result['market_event'] = event
        return result

    def reads_after(self, step, sku='h1-r', product='h1'):
        """Actual later calls whose receipts report this exact target."""
        rows = []
        for index, call in enumerate(self.calls, 1):
            if index <= (step or 0):
                continue
            args = call['args']
            if call['name'] in {'inspect_stock', 'add_to_cart'} and args.get('sku') == sku or call['name'] == 'view' and args.get('product_id') == product:
                rows.append(index)
        return rows


def run_read_tf6(filename, world, monkeypatch, *, read_tool=None, tiers=None, select=None, menu=None):
    """R15 TF6 runner plus one inserted read of the selected cart line before ordering.

    The planner (observed state only, or `select` forcing an adversarial
    target) adds the selected red, then reads it once with `read_tool`, then
    proposes the order. `menu(world, proposal)` may add X1 `next_candidates`.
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
                    if (row := known.get((p['product_id'], v['sku']))) and row['in_stock'] and row['price'] <= 459]
        return min(eligible, key=lambda pair: (rank(*pair), pair[0]['product_id'])) if eligible else None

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
        tool = read_tool or getattr(world, 'read_tool', None)
        if tool and getattr(world, 'read_step', 0) is None and variant['sku'] == 'h1-r':
            return tool, ({'product_id': 'h1', 'sku': 'h1-r'} if tool == 'inspect_stock' else {'product_id': 'h1'}), 'act'
        return 'place_test_order', {'product_id': product['product_id'], 'sku': variant['sku']}, 'act'

    rules = [R15.model_rule(), R15.red_rule()]

    def compile_patch(snapshot):
        name, args, kind = next_action()
        fallback = {'item': '1', 'source_id': 'query', 'quote': world.query, 'tiers': copy.deepcopy(tiers),
                    'trigger': {'kind': 'selected_offer_loss', 'source_id': 'query', 'quote': TRIGGER, 'from_tier': 0, 'to_tier': 1}}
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
                'budget': 459, 'currency': 'PHP', 'budget_quote': 'at or below 459 PHP', 'objective': {'kind': 'none'}, 'duties': [], 'requires_cart': True}

    def interfaces():
        d = DESCRIPTIONS
        cart = {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}
        return [
            {'tool': 'search', 'effect': 'discover', 'quote': d['search'], 'item': '1',
             'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'view', 'effect': 'inspect', 'quote': d['view'], 'slots': {'id': ['product_id']},
             'read': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'],
                      'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency']}},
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
        if menu:
            menu(world, result)
        if snapshot.get('goals') is None:
            result.update(goals=goals(), interfaces=interfaces())
        return result

    class Proxy:
        def __init__(self):
            self.timeout = 40

        def post_verbose(self, path, json_data=None, **kwargs):
            if path == '/environment/call':
                return SimpleNamespace(data=world.respond(json_data), error=None)
            world.inference = getattr(world, 'inference', 0) + 1
            if primary and json_data.get('tools'):
                name, args, kind = next_action()
                if kind != 'act':
                    name, args = 'search', {'query': 'headphones'}
                return SimpleNamespace(data=R15.chat(None, [{'id': 'n', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}],
                                                     model=json_data['model']), error=None)
            if primary:
                world.planner = getattr(world, 'planner', 0) + 1
            snapshot = json.loads(json_data['messages'][-1]['content'])
            return SimpleNamespace(data=R15.chat(json.dumps(compile_patch(snapshot) if primary else propose(snapshot)), model=json_data['model']), error=None)

    clean_env(monkeypatch, module)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: Proxy())
    telemetry = []
    module.run_episode(world.episode(), telemetry=telemetry)
    world.telemetry = telemetry
    return world


# ---------------------------------------------------------------------------
# W01/W05: value-only reply cart (F3), with honest, omitted or false labels.
# ---------------------------------------------------------------------------

def value_cart(filename, first, first_labels, follow, monkeypatch, *, follow_labels=True):
    """First approval reply carries a value-only argument (e.g. `Mauve it is.`).

    `follow(message)` returns the reply to every later non-purchase question;
    purchase questions always get a fresh `Yes.`. `first_labels=None` omits
    all reply interpretations (legacy/omitted label mode). After any
    non-purchase question the scripted planner asks a fresh purchase question.
    """
    from test_mixed_r4_remediation import P
    from test_mixed_alternate_contracts import TransactionProxy
    name = 'X0' if filename == 'agent.py' else 'X1'
    labels = {first: first_labels}
    asked = []

    def classify(text, document):
        found = labels.get(text)
        if found:
            return found
        return [(text, 'reject' if text.lower().startswith('no') else 'accept')]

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
                    self.reply = follow(message)
            result = super().respond(envelope)
            if is_ask and self.reply == first:
                self.approved = self.proposal()
            elif is_ask and not message.startswith('May I buy'):
                self.approved = None
            return result

        def compile(self, snapshot):
            proposal = super().compile(snapshot)
            if name == 'X0' and first_labels is not None:
                P.attach(proposal, snapshot, name, classify, {})
            return proposal

    class Proxy(TransactionProxy):
        def adapt(self, proposal, snapshot):
            if first_labels is not None:
                P.attach(proposal, snapshot, name, classify, {})

    world = World()
    module = load(filename)
    clean_env(monkeypatch, module)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else Proxy)(world))
    module.agent_main(world.episode())
    return world, asked


def exact_withdrawal_of(fragment, question):
    """A question that names this exact fragment for withdrawal (not meaning-only)."""
    return 'withdraw' in question.lower() and fragment.lower() in question.lower()


# ---------------------------------------------------------------------------
# W05: question-scoped indifference matrix (typed label independent of world).
# ---------------------------------------------------------------------------

def indifference(filename, reply, *, label, world_no_preference=True, withdraw='No, I still want that.', split=None):
    """Wesley's suite world: the shopper answers the bulb-type question with `reply`.

    `label`: 'no_preference' (honest for pure indifference), 'answer' (false),
    'accept' (false) or None (omitted/legacy). `split` supplies explicit
    clause labels instead. `world_no_preference` keeps the world's own
    eligibility semantics independent of the model label.
    """
    from test_mixed_r4_remediation import P
    import x0world as W0
    import x1world as W1
    from test_mixed_r3_remediation import target
    name = 'X0' if filename == 'agent.py' else 'X1'
    log = {}

    def classify(actual, document):
        if actual == reply:
            return split or [(actual, label)]
        return [(actual, 'reject' if actual.startswith('No, I still') else 'accept')]
    path = target(filename)
    if name == 'X0':
        class World(W0.SuiteWorld):
            def compile(self, snapshot):
                proposal = super().compile(snapshot)
                if label is not None or split:
                    P.attach(proposal, snapshot, name, classify, log)
                return proposal
        world = World(shopper=W0.Shopper(revise_budget=False, hidden=reply, withdraw=withdraw))
        error = None
        try:
            W0.run(world, path=path)
        except Exception as exc:  # noqa: BLE001 - reported to the test
            error = repr(exc)
    else:
        class World(W1.SuiteWorld):
            def eligible(self, budget):
                saved = self.bulb_answer
                if world_no_preference:
                    self.bulb_answer = None
                try:
                    return super().eligible(budget)
                finally:
                    self.bulb_answer = saved

            def propose(self, snapshot):
                proposal = super().propose(snapshot)
                if label is not None or split:
                    P.attach(proposal, snapshot, name, classify, log)
                return proposal
        world = World(generic=True, shopper=W1.Shopper(hidden=reply, withdraw=withdraw))
        _, _, _, error, _ = W1.run(world, path=path)
    questions = [row['args'].get('message', '') for row in world.calls if row['name'] in {'AskShopper', 'message_shopper'}]
    return {'bought': list(world.bought), 'finished': world.finished, 'steps': len(world.calls), 'questions': questions, 'error': error}


# ---------------------------------------------------------------------------
# W05: registered natural money answers on an unresolved "I've got N" source.
# ---------------------------------------------------------------------------

def money_debt_cart(filename, source, answer, monkeypatch, *, budget=30):
    """`source` is the shopper's whole budget sentence; registered money questions get `answer`."""
    from test_mixed_r4_remediation import P
    from test_mixed_alternate_contracts import TransactionProxy
    name = 'X0' if filename == 'agent.py' else 'X1'

    class World(P.CartWorld):
        def episode(self):
            episode = super().episode()
            episode['environment']['policy_view']['query'] = ('Buy one red item. ' + source + ' Ask for approval before buying. '
                                                              'Add it to the cart and inspect the resulting cart.')
            return episode

        def compile(self, snapshot):
            result = super().compile(snapshot)
            result['budget'] = budget
            return result

        def respond(self, envelope):
            if envelope['action']['name'] == 'AskShopper':
                message = envelope['action']['args'].get('message', '')
                self.reply = 'Yes.' if message.startswith('May I buy') else answer
            return super().respond(envelope)
    world = World()
    module = load(filename)
    clean_env(monkeypatch, module)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else TransactionProxy)(world))
    module.agent_main(world.episode())
    return world, [call['args'].get('message', '') for call in world.calls if call['name'] == 'AskShopper']


# ---------------------------------------------------------------------------
# W08: the immutable reviewed control, loaded from its Git object.
# ---------------------------------------------------------------------------

CONTROL_COMMIT = '497a90f0'
_CONTROLS = {}


def control_module(filename):
    """Load `497a90f0:implementations/mixed_adaptive/<filename>` once into a scratch path."""
    import subprocess
    import tempfile
    from pathlib import Path
    from test_mixed_r4_remediation import P
    if filename not in _CONTROLS:
        root = Path(__file__).resolve().parents[1]
        data = subprocess.run(['git', 'show', CONTROL_COMMIT + ':implementations/mixed_adaptive/' + filename],
                              cwd=root, check=True, capture_output=True).stdout
        folder = Path(tempfile.mkdtemp(prefix='r16-mixed-control-'))
        path = folder / filename
        path.write_bytes(data)
        _CONTROLS[filename] = path
    return P.C.load(_CONTROLS[filename])


def planner_calls(telemetry):
    return sum(1 for row in telemetry if row.get('event') == 'inference' and row.get('purpose') == 'planner')
