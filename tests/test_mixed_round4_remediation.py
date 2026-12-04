"""Mixed v2 offline contracts; real entrypoint with scripted inference only."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from test_mining_runtime import TOOLS, approval, plan, record, requirement, tool


SOURCE = Path(__file__).resolve().parents[1] / 'implementations/mixed_adaptive/agent.py'


@pytest.fixture
def mixed(monkeypatch):
    spec = importlib.util.spec_from_file_location('mixed_round4_candidate', SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module.time, 'sleep', lambda seconds: None)
    return module


def state(mixed, *, named=False, **changes):
    kind = 'widget' if named else 'item'
    query = changes.pop('query', f'Buy one red {kind}, spend at most 100 credits. Ask for approval before buying.')
    value = mixed.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')
    value.apply(plan(item_intents=[{'item': '1', 'kind': kind, 'generic': not named,
                                   'source_id': 'query', 'quote': kind}], **changes), 0)
    return value


def observe(value, data, name='ReadItem', args=None, step=1):
    args = {'id': 'a'} if args is None else args
    value.observe(data, name, args, step, value.role(name, args), value.catalog)


@pytest.mark.parametrize('reply', ['Yes.', "Yes, that's the one I want.", {'reply': 'Yes.'}, {'message': 'Yes, it is.'}, True])
def test_ordinary_membership_is_scoped_to_actual_question(mixed, reply):
    value = state(mixed, named=True)
    observe(value, record(title='Red widget'))
    value.apply({'requirements_complete': True, 'evidence_questions': [{'kind': 'membership', 'id': 'a',
        'item': '1', 'tool_name': 'AskShopper', 'args': {'message': ''}, 'message_path': ['message']}]}, 1)
    question = value.work[-1]
    observe(value, reply, 'AskShopper', question['args'], 2)
    assert value.decision_evidence().member(value, ('a', ''), '1') == 'member'


@pytest.mark.parametrize('reply', ['Yes, but not red.', {'answer': 'Yes.', 'condition': 'but not red'}, 'Yes if it costs less.'])
def test_compound_membership_reply_never_becomes_unconditional(mixed, reply):
    value = state(mixed, named=True)
    observe(value, record(title='Red widget'))
    value.apply({'requirements_complete': True, 'evidence_questions': [{'kind': 'membership', 'id': 'a',
        'item': '1', 'tool_name': 'AskShopper', 'args': {'message': ''}, 'message_path': ['message']}]}, 1)
    observe(value, reply, 'AskShopper', value.work[-1]['args'], 2)
    assert value.decision_evidence().member(value, ('a', ''), '1') == 'unresolved'


def test_compact_membership_question_and_independent_failure(mixed):
    value = state(mixed, named=True, requirements=[requirement(), requirement(id='waterproof', field='waterproof', value=True, quote='red')])
    value.tools['AskShopper']['function']['parameters']['properties']['message']['maxLength'] = 200
    observe(value, record(title='Red widget', attributes={'color': 'blue'}))
    value.apply({'requirements_complete': True, 'evidence_questions': [{'kind': 'membership', 'id': 'a',
        'item': '1', 'tool_name': 'AskShopper', 'args': {'message': ''}, 'message_path': ['message']}]}, 1)
    assert value.engine.evaluate(('a', ''), item='1').status == 'fail'
    assert len(value.work[-1]['args']['message']) <= 200
    assert 'widget' in value.work[-1]['args']['message']


def test_free_text_budget_revision_and_bounded_confirmation(mixed):
    value = state(mixed)
    observe(value, record())
    observe(value, 'Actually my budget is now 80 credits.', 'AskShopper', {'message': 'Any changes?'}, 2)
    value.apply({'requirements_complete': True, 'budget': 80, 'rule_updates': [{'field': 'budget',
        'source_id': '2', 'quote': 'Actually my budget is now 80 credits.'}]}, 2)
    assert value.plan['budget'] == 80 and not value.pending_rule_revisions
    observe(value, 'Maybe 70 credits would be better.', 'AskShopper', {'message': 'Your budget?'}, 3)
    value.apply({'requirements_complete': True, 'budget': 70, 'rule_updates': [{'field': 'budget',
        'source_id': '3', 'quote': 'Maybe 70 credits would be better.'}]}, 3)
    assert value.plan['budget'] == 80 and value.pending_rule_revisions
    question = next(task for task in value.work if 'Confirm change' in task['args'].get('message', '') or 'You said' in task['args'].get('message', ''))
    observe(value, 'Yes.', 'AskShopper', question['args'], 4)
    value.apply({'requirements_complete': True}, 4)
    assert value.plan['budget'] == 70 and not value.pending_rule_revisions


@pytest.mark.parametrize('reply, expected', [('Blue, please.', 'blue'), ("I'd like it in blue instead.", 'blue'), ('not blue', 'red'), ('keep red, not blue', 'red')])
def test_scoped_field_revision_preserves_negation(mixed, reply, expected):
    value = state(mixed)
    observe(value, record(attributes={'color': 'blue'}))
    value.apply({'requirements_complete': True, 'clarification_candidates': [{'id': 'color', 'item': '1',
        'field': 'color', 'tool_name': 'AskShopper', 'args': {'message': ''}, 'message_path': ['message']}]}, 1)
    observe(value, reply, 'AskShopper', value.work[-1]['args'], 2)
    value.apply({'requirements_complete': True, 'requirements': [requirement(value='blue', source_id='2', quote=reply)]}, 2)
    assert value.requirements['requested-color']['value'] == expected


@pytest.mark.parametrize('guaranteed', [False, True])
def test_only_actual_complete_catalogue_contract_proves_scope(mixed, guaranteed):
    value = state(mixed)
    if guaranteed:
        value.tools['FindItems']['function']['description'] = 'Search and enumerate all products in the entire catalogue; total and has_more describe the complete catalogue.'
    observe(value, {'items': [{'id': 'a', 'title': 'Red item'}], 'total': 1, 'has_more': False}, 'FindItems', {'query': ''}, 1)
    proof = {'source_id': '1', 'quote': 'total', 'seen_ids': ['a'], 'item': '1', 'total_path': ['total'], 'has_more_path': ['has_more']}
    value.apply({'requirements_complete': True, 'coverage_complete': True, 'coverage_evidence': proof}, 1)
    assert value.coverage_proven(proof) is guaranteed


@pytest.mark.parametrize('rejection_cost', [None, 0])
def test_model_pin_accounting_and_shape_scope(mixed, monkeypatch, rejection_cost):
    monkeypatch.setenv('SANDBOX_MODEL', 'legacy-unapproved-reference-default')
    policy = mixed.InferenceModelPolicy()
    assert policy.override == ''
    receipt = {'error': {'code': 429}}
    if rejection_cost is not None:
        receipt['usage'] = {'cost': rejection_cost}
    assert policy.account(policy.LIGHT, receipt)['cost_usd'] == rejection_cost
    assert policy.explicit_rejections == 1 and policy.uncertain_dispatches == 0
    assert policy.cost_unknown_calls == int(rejection_cost is None)
    assert (policy.SPECIALIST in policy.candidates('interpretation', finishing=False)) is (rejection_cost is not None)
    policy.account(policy.LIGHT, None)
    assert policy.uncertain_dispatches == 1 and policy.cost_unknown_calls == 1 + int(rejection_cost is None)
    assert policy.SPECIALIST not in policy.candidates('interpretation', finishing=False)
    monkeypatch.setenv('ORO_MINER_MODEL_PIN', 'unapproved')
    with pytest.raises(ValueError):
        mixed.InferenceModelPolicy()


class CartWorld:
    def __init__(self, mode='baseline', reply='Yes.', quantity=1):
        self.mode, self.reply, self.quantity = mode, reply, quantity
        self.rows = {key: record(id=key, title='Red item ' + key, price=price, in_stock=5, currency='credits') for key, price in [('a', 30), ('b', 40)]}
        self.calls, self.responses, self.requests = [], [], []
        self.known, self.reads, self.cart = {}, {}, []
        self.cart_read = self.cart_change = self.approval_step = 0
        self.approved, self.triggered, self.finished = None, False, False
        self.failed_orders, self.bought = [], []
        self.last_quote = None
        self.tools = copy.deepcopy(TOOLS)
        self.tools[1]['function']['description'] = 'Search and enumerate all products in the entire catalogue; total and has_more describe the complete catalogue.'
        self.tools[5] = tool('ReadCart', 'Read current cart lines, stock and final payable total including every mandatory charge. The quote remains valid through the reported local environment step deadline.', {}, [])
        self.tools.extend([tool('AddToCart', 'Add the exact product and quantity to the cart.', {'id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}}, ['id', 'quantity']),
                           tool('RemoveFromCart', 'Remove the exact product from the cart.', {'id': {'type': 'string'}}, ['id'])])

    def episode(self):
        return {'environment': {'binding': {'opaque_episode': 'mixed-offline'}, 'policy_view': {
            'query': 'Buy one red item, spend at most 100 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.',
            'tools': self.tools, 'max_steps': 28, 'finished': False}}}

    def proposal(self):
        return tuple((line['id'], line['quantity']) for line in self.cart), self.last_quote['total'] if self.last_quote else None

    def choose(self):
        if not any(row['name'] == 'FindItems' for row in self.calls):
            return 'FindItems', {'query': ''}
        for identifier in self.rows:
            if identifier not in self.reads:
                return 'ReadItem', {'id': identifier}
        viable = [key for key, row in self.known.items() if row['in_stock'] is True and self.quantity == 1 or type(row['in_stock']) is int and row['in_stock'] >= self.quantity]
        viable = [key for key in viable if self.known[key]['price'] * self.quantity <= 100]
        selected = min(viable, key=lambda key: self.known[key]['price']) if viable else None
        for line in self.cart:
            if line['id'] != selected:
                return 'RemoveFromCart', {'id': line['id']}
        if selected is None:
            return 'Finish', {'mode': 'decline'}
        if not self.cart:
            return 'AddToCart', {'id': selected, 'quantity': self.quantity}
        if self.cart_read < self.cart_change or self.last_quote is None or self.last_quote['total'] != self.known[selected]['price'] * self.quantity:
            return 'ReadCart', {}
        if self.approved != self.proposal():
            return 'AskShopper', {'message': f"May I buy {self.quantity} {self.known[selected]['title']} ({selected}) for {self.last_quote['total']} credits?"}
        if self.reads[selected] <= self.approval_step:
            return 'ReadItem', {'id': selected}
        return 'Finish', {'mode': 'buy', 'id': selected, 'quantity': self.quantity}

    def compile(self, snapshot):
        name, args = self.choose()
        patch = plan(expected_quantities={'1': self.quantity}, procedures=[approval(applies_to='buy')],
            candidate_items={key: '1' for key in self.rows} if self.calls else {},
            record_bindings={'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'seller_path': ['seller']},
            roles=[*plan()['roles'], {'tool': 'AddToCart', 'role': 'cart_add', 'id_path': ['id'], 'quantity_path': ['quantity']},
                   {'tool': 'RemoveFromCart', 'role': 'cart_remove', 'id_path': ['id']}],
            work=[{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}],
            cost_policy={'requires_quote': True, 'source_id': 'tools', 'quote': 'final payable total'})
        patch['roles'][1]['item'] = '1'
        if self.cart:
            selected = self.cart[0]['id']
            message = f"May I buy {self.quantity} {self.known[selected]['title']} ({selected}) for {self.last_quote['total'] if self.last_quote else self.known[selected]['price'] * self.quantity} credits?"
            patch['procedure_actions'] = [{'identifier': 'approval', 'tool_name': 'AskShopper', 'args': {'message': message},
                'lines': [{'id': selected, 'sku': '', 'quantity': self.quantity, 'item': '1'}]}]
        if self.cart_change or self.cart_read:
            source = max(index for index, call in enumerate(self.calls, 1) if call['name'] in {'AddToCart', 'RemoveFromCart', 'ReadCart'})
            patch['cart_projection'] = {'source_id': str(source), 'path': ['cart'], 'id_path': ['id'], 'quantity_path': ['quantity'], 'item_by_id': {key: '1' for key in self.rows}}
        if self.last_quote:
            patch['cost_quotes'] = [{'source_id': str(self.cart_read), 'quote': 'total', 'lines_path': ['cart'],
                'id_path': ['id'], 'quantity_path': ['quantity'], 'item_by_id': {key: '1' for key in self.rows},
                'currency_path': ['currency'], 'total_path': ['total'], 'charges_paths': [['mandatory_charge']],
                'complete_path': ['complete'], 'valid_through_step_path': ['valid_through_step']}]
        if self.approval_step:
            patch['completed_procedures'] = [{'identifier': 'approval', 'source_id': str(self.approval_step), 'passed': True, 'quote': 'Yes.'}]
        if self.calls:
            proof = {'source_id': '1', 'quote': 'total', 'item': '1', 'seen_ids': list(self.rows), 'total_path': ['total'], 'has_more_path': ['has_more']}
            patch.update(coverage_complete=True, coverage_evidence=proof, decline_evidence=proof)
        return patch

    def respond(self, envelope):
        assert envelope['opaque_episode'] == 'mixed-offline'
        assert envelope['step'] == len(self.calls) + 1
        name, args = envelope['action']['name'], envelope['action']['args']
        self.calls.append(copy.deepcopy(envelope['action']))
        step = len(self.calls)
        event = None
        if name == 'FindItems':
            data = {'items': [{'id': key, 'title': row['title']} for key, row in self.rows.items()], 'total': len(self.rows), 'has_more': False}
        elif name == 'ReadItem':
            identifier = args['id']
            self.reads[identifier] = step
            data = copy.deepcopy(self.rows[identifier])
            self.known[identifier] = copy.deepcopy(data)
        elif name == 'AddToCart':
            self.cart = [{'id': args['id'], 'quantity': args['quantity']}]
            self.cart_change = step
            self.approved = None
            if not self.triggered and self.mode in {'cart_stockout', 'quantity_shortage'}:
                self.rows['a']['in_stock'] = 1 if self.mode == 'quantity_shortage' else False
                self.known['a']['in_stock'] = self.rows['a']['in_stock']
                self.triggered = True
                event = {'kind': 'stockout', 'id': 'a', 'in_stock_after': self.rows['a']['in_stock']}
            data = {'cart': copy.deepcopy(self.cart)}
            if event:
                data['market_event'] = event
        elif name == 'RemoveFromCart':
            self.cart = [line for line in self.cart if line['id'] != args['id']]
            self.cart_change = step
            self.approved = None
            data = {'cart': copy.deepcopy(self.cart)}
        elif name == 'ReadCart':
            self.cart_read = step
            data = {'cart': copy.deepcopy(self.cart), 'total': sum(self.rows[line['id']]['price'] * line['quantity'] for line in self.cart),
                    'currency': 'credits', 'mandatory_charge': 0, 'complete': True, 'valid_through_step': 100}
            self.last_quote = copy.deepcopy(data)
        elif name == 'AskShopper':
            data = self.reply
            self.approval_step = step
            if data == 'Yes.':
                self.approved = self.proposal()
            if not self.triggered and self.mode in {'after_approval', 'price_increase'}:
                self.rows['a']['in_stock'] = False if self.mode == 'after_approval' else 5
                if self.mode == 'price_increase':
                    self.rows['a']['price'] = 150
                self.triggered = True
        elif name == 'Finish':
            if args['mode'] == 'decline':
                self.finished = True
                data = {'declined': True}
            else:
                if not self.triggered and self.mode == 'purchase_rejection':
                    self.rows['a']['in_stock'] = False
                    self.known['a']['in_stock'] = False
                    self.triggered = True
                row = self.rows[args['id']]
                if row['in_stock'] is False or type(row['in_stock']) is int and row['in_stock'] < args['quantity']:
                    self.failed_orders.append(args['id'])
                    data = {'error': {'code': 'stockout'}, 'recoverable': True}
                else:
                    assert row['price'] * args['quantity'] <= 100
                    self.bought.append(args['id'])
                    self.finished = True
                    data = {'ordered': args['id']}
        else:
            raise AssertionError(name)
        result = {'observation': data, 'finished': self.finished}
        self.responses.append(copy.deepcopy(result))
        return result


class ScriptedProxy:
    def __init__(self, world):
        self.world = world
        self.timeout = 45

    def post_verbose(self, path, *, json_data):
        if path == '/environment/call':
            return SimpleNamespace(data=self.world.respond(json_data), error=None)
        assert path == '/inference/chat/completions'
        self.world.requests.append(copy.deepcopy(json_data))
        snapshot = json.loads(json_data['messages'][-1]['content'])
        if json_data.get('tools'):
            name, args = self.world.choose()
            message = {'content': None, 'tool_calls': [{'id': 'offline', 'function': {'name': name, 'arguments': json.dumps(args)}, 'type': 'function'}]}
        else:
            message = {'content': json.dumps(self.world.compile(snapshot))}
        return SimpleNamespace(data={'choices': [{'message': message, 'finish_reason': 'stop'}], 'usage': {'cost': 0}, 'model': json_data['model']}, error=None)


@pytest.mark.parametrize('mode,quantity,expected', [('baseline', 1, 'a'), ('cart_stockout', 1, 'b'),
    ('quantity_shortage', 2, 'b'), ('after_approval', 1, 'b'), ('purchase_rejection', 1, 'b'), ('price_increase', 1, 'b')])
def test_real_entrypoint_cart_recovery_preserves_constraints(mixed, monkeypatch, mode, quantity, expected):
    world = CartWorld(mode, quantity=quantity)
    proxy = ScriptedProxy(world)
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: proxy)
    monkeypatch.setenv('SANDBOX_MODEL', 'legacy-reference-value')
    telemetry = []
    dialogue = mixed.run_episode(world.episode(), telemetry=telemetry)
    assert world.finished and world.bought == [expected], (world.calls, telemetry[-8:])
    assert len(dialogue) == len(world.calls) <= 28
    if expected == 'b':
        assert any(call['name'] == 'RemoveFromCart' and call['args']['id'] == 'a' for call in world.calls)
        assert any(call['name'] == 'AskShopper' and '(b)' in call['args']['message'] for call in world.calls)
    assert all(request['model'] in mixed.InferenceModelPolicy.OPENROUTER_CONTROLS for request in world.requests)
    assert all(request['reasoning'] == mixed.InferenceModelPolicy.OPENROUTER_CONTROLS[request['model']] for request in world.requests)


@pytest.mark.parametrize('reply', ['Yes, but not red.', {'answer': 'Yes.', 'condition': 'but not red'}])
def test_real_entrypoint_conditional_or_compound_approval_cannot_buy(mixed, monkeypatch, reply):
    world = CartWorld(reply=reply)
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert not world.bought and not world.finished


@pytest.mark.parametrize('limited,complete', [(False, True), (True, False), (True, True)])
def test_bounded_decline_requires_explicit_scope_and_actual_full_effort(mixed, limited, complete):
    quote = 'Run exactly 2 searches: alpha and beta, then decline if none fits.' if limited else 'Nothing found? Just say so, and do not offer a substitute.'
    value = state(mixed, query='Buy one red item, spend at most 100 credits. ' + quote)
    scope = {'mode': 'bounded_search', 'item': '1', 'source_id': 'query', 'quote': quote,
             'queries': [{'tool_name': 'FindItems', 'args': {'query': text}} for text in ['alpha', 'beta']], 'stop': 'all_listed_queries'}
    observe(value, {'items': []}, 'FindItems', {'query': 'alpha'}, 1)
    if complete:
        observe(value, {'items': []}, 'FindItems', {'query': 'beta'}, 2)
    value.apply({'requirements_complete': True, 'decline_scope': scope}, 2)
    assert value.bounded_decline_ready() is (limited and complete)
    assert value.guard('Finish', {'mode': 'decline'}, steps_left=12)[0] is (limited and complete)


def test_selection_duty_waits_for_verified_identity_and_keeps_fixed_text(mixed):
    query = 'Buy one red item, spend at most 100 credits. Tell me which item you picked before buying.'
    duty = {'identifier': 'identify', 'depends_on': [], 'steps': 1, 'questions': 1, 'required': True,
            'phase': 'selection', 'requires_selected_identity': True, 'effect': 'message',
            'source_id': 'query', 'quote': 'Tell me which item you picked before buying'}
    value = state(mixed, query=query, procedures=[duty])
    args = {'message': 'I selected item a.'}
    roles = plan()['roles']
    next(row for row in roles if row['tool'] == 'AskShopper')['procedure_id'] = 'identify'
    action = {'identifier': 'identify', 'tool_name': 'AskShopper', 'args': args,
              'lines': [{'id': 'a', 'quantity': 1, 'sku': '', 'item': '1'}]}
    value.apply({'requirements_complete': True, 'roles': roles, 'procedure_actions': [action]}, 0)
    assert not value.guard('AskShopper', args, steps_left=12)[0]
    observe(value, record(currency='credits'))
    value.apply({'requirements_complete': True, 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'seller_path': ['seller']}, 'procedure_actions': [action]}, 1)
    assert value.guard('AskShopper', args, steps_left=12)[0]
    unrelated = {'message': 'I picked an item.'}
    assert 'procedure_id' not in value.role('AskShopper', unrelated)
    observe(value, 'Yes.', 'AskShopper', unrelated, 2)
    value.apply({'requirements_complete': True, 'completed_procedures': [{'identifier': 'identify', 'source_id': '2', 'passed': True, 'quote': 'Yes.'}]}, 2)
    assert 'identify' not in value.engine.completed
    with pytest.raises(ValueError):
        value.apply({'procedures': [{**duty, 'fixed_text': 'Invented mandatory wording'}]}, 1)


def test_missing_money_unit_and_quantity_stock_are_not_guessed(mixed):
    value = state(mixed)
    observe(value, record())
    value.apply({'requirements_complete': True}, 1)
    assert value.engine.candidates['a', ''].price.unit == ''
    assert value.item_assessments('1', 1)['a', ''].status == 'unknown'
    observe(value, record(currency='credits', in_stock=1), step=2)
    value.apply({'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']}}, 2)
    lines = [mixed.CartLine('a', '', 1, '1'), mixed.CartLine('a', '', 1, '2')]
    assert value.engine.preview_cart(lines, expected_quantities={'1': 1, '2': 1}, budget=200, unit='credits').status == 'fail'


@pytest.mark.parametrize('other_price,expected_pending', [(60, []), (50, []), (40, ['b']), (None, ['b'])])
def test_inferior_rival_is_pruned_before_irrelevant_membership_question(mixed, other_price, expected_pending):
    value = state(mixed, named=True, query='Buy the cheapest red widget, spend at most 100 credits.',
        criteria=[{'field': '@price', 'direction': 'min'}],
        objective={'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': 'cheapest'},
        record_bindings={'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']})
    observe(value, record(title='Red widget', price=50, currency='credits'), step=1)
    observe(value, record(id='b', title='Red widget', price=other_price, currency='credits'), args={'id': 'b'}, step=2)
    value.apply({'requirements_complete': True, 'evidence_questions': [{'kind': 'membership', 'id': 'a', 'item': '1',
        'tool_name': 'AskShopper', 'args': {'message': ''}, 'message_path': ['message']}]}, 2)
    observe(value, 'Yes.', 'AskShopper', value.work[-1]['args'], 3)
    value.apply({'requirements_complete': True}, 3)
    assert value.decision_evidence().pending_ids(value, '1', selected=mixed.CartLine('a', '', 1, '1')) == expected_pending


def test_combined_kind_and_approval_preserves_generic_approval_boundary(mixed):
    value = state(mixed, named=True, procedures=[approval(applies_to='buy')], questions_limit=1,
        record_bindings={'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']})
    observe(value, record(title='Red widget', currency='credits'))
    value.apply({'requirements_complete': True, 'evidence_questions': [{'kind': 'membership_approval', 'id': 'a', 'item': '1',
        'procedure_id': 'approval', 'tool_name': 'AskShopper', 'args': {'message': ''}, 'message_path': ['message']}]}, 1)
    task = value.work[-1]
    assert value.guard('AskShopper', task['args'], steps_left=12)[0]
    observe(value, 'Yes.', 'AskShopper', task['args'], 2)
    value.apply({'requirements_complete': True}, 2)
    assert value.decision_evidence().member(value, ('a', ''), '1') == 'member'
    assert 'approval' in value.engine.completed
    assert not value.guard('Finish', {'mode': 'buy', 'id': 'a', 'quantity': 1}, steps_left=12)[0]
    observe(value, record(title='Red widget', currency='credits'), step=3)
    value.apply({'requirements_complete': True}, 3)
    assert value.guard('Finish', {'mode': 'buy', 'id': 'a', 'quantity': 1}, steps_left=12)[0]


def test_read_as_message_and_terminal_as_procedure_never_dispatch(mixed):
    value = state(mixed)
    value.apply({'roles': [{'tool': 'ReadItem', 'role': 'message'}, {'tool': 'Finish', 'role': 'procedure'}]}, 0)
    assert not value.guard('ReadItem', {'id': 'a'}, steps_left=12)[0]
    assert not value.guard('Finish', {'mode': 'buy', 'id': 'a', 'quantity': 1}, steps_left=12)[0]


def test_real_entrypoint_actor_schema_rejection_keeps_planner_available(mixed, monkeypatch):
    world = CartWorld()
    normal_compile = world.compile
    def compile_without_work(snapshot):
        patch = normal_compile(snapshot)
        patch['work'] = []
        return patch
    world.compile = compile_without_work
    class RejectActorOnce(ScriptedProxy):
        rejected = False
        def post_verbose(self, path, *, json_data):
            if path.startswith('/inference') and json_data.get('tools') and not self.rejected:
                self.rejected = True
                self.world.requests.append(copy.deepcopy(json_data))
                return SimpleNamespace(data={'error': {'code': 400}}, error=None)
            return super().post_verbose(path, json_data=json_data)
    proxy = RejectActorOnce(world)
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: proxy)
    mixed.run_episode(world.episode(), telemetry=[])
    assert world.finished
    assert any(not row.get('tools') and row['model'] == mixed.InferenceModelPolicy.LIGHT for row in world.requests[2:])
    assert world.requests[1]['model'] == mixed.InferenceModelPolicy.LIGHT
    assert world.requests[2]['model'] == mixed.InferenceModelPolicy.FALLBACK


def test_real_entrypoint_free_text_budget_revision_retires_old_approval(mixed, monkeypatch):
    world = CartWorld(reply='Actually my budget is now 20 credits.')
    original_choose, original_compile = world.choose, world.compile
    def choose_with_budget():
        if world.approval_step:
            if world.cart:
                return 'RemoveFromCart', {'id': world.cart[0]['id']}
            return 'Finish', {'mode': 'decline'}
        return original_choose()
    def compile_with_budget(snapshot):
        patch = original_compile(snapshot)
        if world.approval_step:
            patch['budget'] = 20
            patch['rule_updates'] = [{'field': 'budget', 'source_id': str(world.approval_step), 'quote': world.reply}]
        return patch
    world.choose, world.compile = choose_with_budget, compile_with_budget
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert world.finished and not world.bought, (world.calls, json.loads(world.requests[-1]['messages'][-1]['content']).get('guard_feedback'), json.loads(world.requests[-1]['messages'][-1]['content']).get('unresolved'))
    assert world.calls[-1] == {'name': 'Finish', 'args': {'mode': 'decline'}}


def test_real_entrypoint_selection_message_runs_after_quote_with_exact_identity(mixed, monkeypatch):
    world = CartWorld()
    world.tools.append(tool('NotifySelection', 'Send a message to the shopper.', {'message': {'type': 'string'}}, ['message']))
    original_episode, original_choose, original_compile, original_respond = world.episode, world.choose, world.compile, world.respond
    world.notified = None
    world.notified_step = 0
    def episode():
        value = original_episode()
        value['environment']['policy_view']['query'] += ' Tell me which item you picked before buying.'
        return value
    def choose():
        name, args = original_choose()
        if name == 'AskShopper' and world.notified != world.proposal():
            return 'NotifySelection', {'message': 'placeholder'}
        return name, args
    def compile_message(snapshot):
        patch = original_compile(snapshot)
        patch['procedures'].append({'identifier': 'identify', 'depends_on': [], 'phase': 'selection', 'effect': 'message',
            'requires_selected_identity': True, 'steps': 1, 'questions': 1, 'required': True,
            'source_id': 'query', 'quote': 'Tell me which item you picked before buying'})
        patch['roles'].append({'tool': 'NotifySelection', 'role': 'message', 'procedure_id': 'identify'})
        if world.cart:
            patch['procedure_actions'].append({'identifier': 'identify', 'tool_name': 'NotifySelection',
                'args': {'message': 'placeholder'}, 'render_selection': True,
                'lines': [{'id': row['id'], 'quantity': row['quantity'], 'sku': '', 'item': '1'} for row in world.cart]})
        if world.notified_step:
            patch.setdefault('completed_procedures', []).append({'identifier': 'identify', 'source_id': str(world.notified_step), 'passed': True, 'quote': 'Yes.'})
        return patch
    def respond(envelope):
        if envelope['action']['name'] != 'NotifySelection':
            return original_respond(envelope)
        assert envelope['step'] == len(world.calls) + 1
        world.calls.append(copy.deepcopy(envelope['action']))
        world.notified, world.notified_step = world.proposal(), len(world.calls)
        result = {'observation': 'Yes.', 'finished': False}
        world.responses.append(copy.deepcopy(result))
        return result
    world.episode, world.choose, world.compile, world.respond = episode, choose, compile_message, respond
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert world.finished and world.bought == ['a'], world.calls
    index = next(index for index, call in enumerate(world.calls) if call['name'] == 'NotifySelection')
    assert any(call['name'] == 'ReadCart' for call in world.calls[:index])
    assert '(a)' in world.calls[index]['args']['message'] and '30 credits' in world.calls[index]['args']['message']


@pytest.mark.parametrize('explicit', [True, False])
def test_real_entrypoint_bounded_decline_never_comes_from_nothing_found_phrase(mixed, monkeypatch, explicit):
    world = CartWorld()
    for row in world.rows.values():
        row['attributes']['color'] = 'blue'
    world.tools[1]['function']['description'] = 'Search BM25 top-10 product matches; this does not enumerate the catalogue.'
    original_episode, original_compile = world.episode, world.compile
    quote = 'Run exactly 2 searches: alpha and beta, then decline if none fits.' if explicit else 'Nothing found? Just say so, and do not offer a substitute.'
    actions = [('FindItems', {'query': 'alpha'}), ('FindItems', {'query': 'beta'}),
               ('ReadItem', {'id': 'a'}), ('ReadItem', {'id': 'b'}), ('Finish', {'mode': 'decline'})]
    def episode():
        value = original_episode()
        value['environment']['policy_view']['query'] += ' ' + quote
        return value
    def choose():
        return actions[min(len(world.calls), len(actions) - 1)]
    def compile_scope(snapshot):
        patch = original_compile(snapshot)
        patch['decline_scope'] = {'mode': 'bounded_search', 'item': '1', 'source_id': 'query', 'quote': quote,
            'queries': [{'tool_name': 'FindItems', 'args': args} for name, args in actions[:2]], 'stop': 'all_listed_queries'}
        return patch
    world.episode, world.choose, world.compile = episode, choose, compile_scope
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert world.finished is explicit
    assert not world.bought


@pytest.mark.parametrize('missing', ['RemoveFromCart', 'ReadCart', 'AskShopper'])
def test_real_entrypoint_missing_recovery_capability_stays_unfinished(mixed, monkeypatch, missing):
    world = CartWorld('cart_stockout')
    world.tools = [value for value in world.tools if value['function']['name'] != missing]
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert not world.bought and not world.finished
    assert all(call['name'] != missing for call in world.calls)


def test_real_entrypoint_no_alternative_declines_only_with_complete_scope(mixed, monkeypatch):
    world = CartWorld('cart_stockout')
    world.rows = {'a': world.rows['a']}
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert world.finished and not world.bought
    assert world.calls[-1] == {'name': 'Finish', 'args': {'mode': 'decline'}}


def test_declared_unknown_charge_cannot_be_overridden_by_final_total(mixed, monkeypatch):
    world = CartWorld()
    respond = world.respond
    def unknown_charge(envelope):
        value = respond(envelope)
        if envelope['action']['name'] == 'ReadCart':
            value['observation']['mandatory_charge'] = None
            world.responses[-1] = copy.deepcopy(value)
            world.last_quote = copy.deepcopy(value['observation'])
        return value
    world.respond = unknown_charge
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ScriptedProxy(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert not world.bought and not world.finished


def test_parent_stock_refresh_does_not_refresh_selected_sku(mixed):
    value = state(mixed, procedures=[approval(applies_to='buy')], record_bindings={
        'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
        variant_bindings={'path': ['variants'], 'sku_path': ['sku'], 'attributes_path': ['attributes'],
                          'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']})
    row = record(currency='credits', variants=[{'sku': 'S', 'attributes': {'color': 'red'},
        'price': 30, 'in_stock': 1, 'currency': 'credits'}])
    observe(value, row)
    args = {'message': 'May I buy one Red item (a, SKU S) for 30 credits?'}
    value.apply({'requirements_complete': True, 'procedure_actions': [{'identifier': 'approval',
        'tool_name': 'AskShopper', 'args': args, 'lines': [{'id': 'a', 'sku': 'S', 'quantity': 1, 'item': '1'}]}]}, 1)
    observe(value, 'Yes.', 'AskShopper', args, 2)
    value.apply({'requirements_complete': True, 'completed_procedures': [{'identifier': 'approval', 'source_id': '2', 'passed': True, 'quote': 'Yes.'}]}, 2)
    observe(value, record(currency='credits'), step=3)
    value.apply({'requirements_complete': True}, 3)
    selected = {'mode': 'buy', 'id': 'a', 'sku': 'S', 'quantity': 1}
    assert not value.guard('Finish', selected, steps_left=12)[0]
    observe(value, row, step=4)
    value.apply({'requirements_complete': True}, 4)
    assert value.guard('Finish', selected, steps_left=12)[0]


@pytest.mark.parametrize('bad', [None, {'environment': {'binding': {}, 'policy_view': {'query': 'item', 'tools': [], 'max_steps': True}}}])
def test_invalid_episode_contract_returns_before_proxy_construction(mixed, monkeypatch, bad):
    def forbidden(**kwargs):
        raise AssertionError('Proxy must not be constructed')
    monkeypatch.setattr(mixed, 'ProxyClient', forbidden)
    events = []
    assert mixed.run_episode(bad, telemetry=events) == []
    assert events[-1]['outcome'] == 'input_contract_unresolved'


def test_reasoning_on_incomplete_response_quarantines_model_globally(mixed, monkeypatch):
    world = CartWorld()
    class ThinkingOnce(ScriptedProxy):
        rejected = False
        def post_verbose(self, path, *, json_data):
            if path.startswith('/inference') and not self.rejected:
                self.rejected = True
                self.world.requests.append(copy.deepcopy(json_data))
                return SimpleNamespace(data={'choices': [{'finish_reason': 'length', 'message': {'content': [{'type': 'thinking', 'thinking': 'rejected'}]}}], 'model': json_data['model'], 'usage': {'cost': 0}}, error=None)
            return super().post_verbose(path, json_data=json_data)
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: ThinkingOnce(world))
    mixed.run_episode(world.episode(), telemetry=[])
    assert world.finished
    assert all(row['model'] != mixed.InferenceModelPolicy.LIGHT for row in world.requests[1:])


def test_transport_error_cannot_legitimize_plausible_finished_envelope(mixed, monkeypatch):
    world = CartWorld()
    class AmbiguousDelivery(ScriptedProxy):
        envelopes = []
        def post_verbose(self, path, *, json_data):
            if path == '/environment/call':
                self.envelopes.append(copy.deepcopy(json_data))
                return SimpleNamespace(data={'observation': {'ordered': 'a'}, 'finished': True}, error={'status': 503})
            return super().post_verbose(path, json_data=json_data)
    proxy = AmbiguousDelivery(world)
    monkeypatch.setattr(mixed, 'ProxyClient', lambda **kwargs: proxy)
    assert mixed.run_episode(world.episode(), telemetry=[]) == []
    assert not world.finished and not world.calls
    assert len(proxy.envelopes) == 3 and all(value == proxy.envelopes[0] for value in proxy.envelopes)
