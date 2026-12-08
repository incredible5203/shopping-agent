"""R11 native SINGLE completion, source-scoped debt and envelope contracts.

Truthful adapters expose records and source meanings, never next actions. Git
controls preserve the reviewed bytes; synthetic completions are not race scores.
"""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product
from test_single_r3_remediation import run_recorded_tf6
from test_single_r10_remediation import money_case
from test_single_partial_money_direction import episode as partial_money
from r3_tf6_world import RecordedTF6World

ROOT = Path(__file__).resolve().parents[1]
CONTROL = '7a65782'
CONTROL_HASHES = {'agent.py': 'deca9ab42e688bbf816ffe71a6c4b66136ce238ad361464cbf887e5d909f7093', 'alternate.py': 'd5ebb77cbe1951e74c6aaf9949d6979a0dde26bdb326c32a0bba25ade3af88a0'}


def load_control(candidate, directory):
    filename = 'agent.py' if hasattr(candidate, 'VerificationFSM') else 'alternate.py'
    raw = subprocess.check_output(['git', 'show', CONTROL+':implementations/single_precision/'+filename], cwd=ROOT)
    assert hashlib.sha256(raw).hexdigest() == CONTROL_HASHES[filename]
    path = directory/filename
    path.write_bytes(raw)
    name = 'single_r11_control_'+filename.replace('.', '_')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def tf6(candidate, monkeypatch, *, mode='normal', limit=30, topk=False, no_message=False, short_message=False):
    world = RecordedTF6World(mode)
    original_episode, original_handle = world.episode, world.handle
    world.max_steps = limit
    if no_message:
        world.tools = [t for t in world.tools if t['function']['name'] != 'message']
    if short_message:
        next(t for t in world.tools if t['function']['name'] == 'message')['function']['parameters']['properties']['content']['maxLength'] = 60
    def episode():
        value = original_episode()
        value['environment']['policy_view']['max_steps'] = limit
        return value
    def handle(name, args):
        value = original_handle(name, args)
        if topk and name in {'search', 'filter'}:
            value.pop('complete', None)
            value.pop('total', None)
        return value
    world.episode, world.handle = episode, handle
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    return world, events


@pytest.mark.parametrize('limit', list(range(6, 31)))
def test_native_staged_normal_cart_has_no_preview_oscillation(candidate, monkeypatch, limit):
    world, events = tf6(candidate, monkeypatch, limit=limit)
    if limit < 7 and hasattr(candidate, 'PrecisionProofs'):
        assert not world.orders
        return
    if hasattr(candidate, 'PrecisionProofs'):
        # Every budget that can finish must keep the staged eligible basket.
        assert world.orders, (limit, world.calls, events)
        assert sum(c['name'] == 'add_to_cart' for c in world.calls) == 1
    else:
        assert world.orders, (limit, world.calls, events)
    assert world.orders[-1]['sku'] == 'h1-r'


@pytest.mark.parametrize('no_message,short_message', [(True, False), (False, True)])
def test_absent_or_schema_impossible_optional_discovery_does_not_stop_purchase(candidate, monkeypatch, no_message, short_message):
    if no_message:
        world = World(products=[product('a'), product('b', price=40)])
        world.products[0]['attributes']['incidental'] = 'x'
        world.products[1]['attributes']['incidental'] = 'y'
        world.tools = [t for t in world.tools if t['function']['name'] != 'AskShopper']
        def truthful(c): c['tools'] = [d for d in c['tools'] if d['role'] != 'message']
        _, events = run(candidate, monkeypatch, world, truthful)
        assert chosen(world)['id'] == 'a', (world.calls, events)
    else:
        world, events = tf6(candidate, monkeypatch, short_message=True)
        assert world.orders and world.orders[-1]['sku'] == 'h1-r', (world.calls, events)


@pytest.mark.parametrize('topk', [False, True])
def test_real_stockout_releases_stage_but_topk_does_not_prove_fallback(candidate, monkeypatch, topk):
    world, events = tf6(candidate, monkeypatch, mode='stockout', topk=topk)
    assert bool(world.orders) is (not topk), (world.calls, events)
    if world.orders:
        assert world.orders[-1]['sku'] == 'h2-b'
        assert sum(c['name'] == 'add_to_cart' for c in world.calls) == 2
        assert sum(c['name'] == 'remove_from_cart' for c in world.calls) == 1


@pytest.mark.parametrize('source', ['100 credits is my limit', 'A maximum spend of 100 credits', 'A 100 credits ceiling', 'My budget is around 100 credits', '100 credits being my ceiling', 'No more than a 100 credits outlay'])
@pytest.mark.parametrize('price', [99, 100, 101])
@pytest.mark.parametrize('response', ['At most 100 credits.', 'At most 100 credits; 100 itself is fine.', 'Below 100 credits; 100 itself is not allowed.'])
def test_registered_native_scalar_accepts_only_same_operand_complete_relation(candidate, monkeypatch, source, price, response):
    world, _, events = money_case(candidate, monkeypatch, source=source, price=price, response=response)
    assert bool(world.purchases) is (price < 100 if response.startswith('Below') else price <= 100), (world.calls, events)
    if world.purchases:
        assert world.reply_count == 2


@pytest.mark.parametrize('answer', ['At most 100 credits; 100 itself is not allowed.', 'Below 100 credits; 100 itself is fine.', 'At most 100 credits; 101 itself is fine.', 'At most 100 credits; 100 tokens is fine.', 'At most 100 credits. Include a cable.'])
def test_money_boundary_echo_cannot_hide_opposition_or_independent_duties(candidate, monkeypatch, answer):
    world, _, events = money_case(candidate, monkeypatch, response=answer)
    assert not world.purchases, (world.calls, events)


@pytest.mark.parametrize('price', [19, 20, 25, 30, 31])
@pytest.mark.parametrize('answer', ['At least 20 credits and at most 30 credits.', 'Above 20 credits and below 30 credits.'])
def test_registered_complete_range_keeps_both_endpoints(candidate, monkeypatch, price, answer):
    source = 'My total budget is between 20 credits and 30 credits'
    world = World(products=[product(price=price)], budget=30, approval=True)
    world.query = 'Buy one red widget. '+source+'. Ask for approval before buying. Use at most four questions.'
    world.shopper = lambda m: answer if 'Budget meaning only.' in m else 'Yes.'
    def mutate(c):
        c.update(complete=False, coverage_complete=True, partial_reason='monetary_relation', money_debts=[{'quote': source, 'amount': n, 'unit': 'credits'} for n in (20, 30)])
        c['rules']['budget'] = None
        c['clauses'] = [{'quote': 'Buy one red widget', 'kind': 'hard', 'targets': ['1', 'color']}, {'quote': source, 'kind': 'unresolved', 'targets': ['budget']}, {'quote': 'Ask for approval before buying', 'kind': 'procedure', 'targets': ['approval']}, {'quote': 'Use at most four questions', 'kind': 'procedure', 'targets': ['questions_limit']}]
    _, events = run(candidate, monkeypatch, world, mutate)
    assert bool(world.purchases) is (20 <= price <= 30 if answer.startswith('At least') else 20 < price < 30), (world.calls, events)


@pytest.mark.parametrize('bad', ['list_target', 'criteria_none', 'missing_sku_path'])
def test_malformed_nested_contracts_repair_or_stop_before_effect(candidate, monkeypatch, bad):
    world = World(approval=True)
    class Bad(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            ctx = json.loads(payload['messages'][-1]['content'])
            if bad == 'list_target' and 'reply' in ctx:
                value['changes'] = [{'action': 'add', 'target': ['bad'], 'value': 'red', 'quote': ctx['reply']}]
            elif 'query' in ctx and 'tools' in ctx:
                if bad == 'criteria_none': value['objective']['criteria'] = None
                if bad == 'missing_sku_path':
                    for d in value['tools']:
                        if d['role'] == 'buy': d['paths'] = {}
            return value
    _, events = run(candidate, monkeypatch, world, proxy=Bad)
    assert not world.purchases
    assert not any(e.get('error_class') in {'TypeError', 'IndexError', 'AttributeError'} for e in events)


@pytest.mark.parametrize('formatting', ['whole_fence', 'prose_fence', 'two_objects', 'thinking'])
def test_outer_json_fence_is_only_a_format_adapter(candidate, monkeypatch, formatting):
    world = World(approval=True)
    class Framed(TraceProxy):
        def post(self, path, *, json_data):
            value = super().post(path, json_data=json_data)
            if path != '/environment/call' and isinstance(value, dict):
                content = value['choices'][0]['message']['content']
                value['choices'][0]['message']['content'] = {'whole_fence': '```json\n'+content+'\n```', 'prose_fence': 'Here is JSON\n```json\n'+content+'\n```', 'two_objects': '```json\n'+content+'\n{}\n```', 'thinking': '<think>analysis</think>\n```json\n'+content+'\n```'}[formatting]
            return value
    _, events = run(candidate, monkeypatch, world, proxy=Framed)
    # R18 plan section 2 (common): a reply is accepted only as a single JSON object followed by whitespace; a fence
    # is never unwrapped (frozen kevin/single/*/b_code_fence: safe stop). With every reply framed, no contract is
    # accepted and no order is placed, whatever the framing.
    assert not world.purchases, events


def transform_receipts(monkeypatch, transform):
    """Change evidence adapter output, never scheduler actions or native state."""
    original = TraceProxy.post
    def post(self, path, *, json_data):
        value = original(self, path, json_data=json_data)
        if path == '/inference/chat/completions' and isinstance(value, dict):
            context = json.loads(json_data['messages'][-1]['content'])
            current = json.loads(value['choices'][0]['message']['content'])
            current = transform(context, current)
            value['choices'][0]['message']['content'] = json.dumps(current)
        return value
    monkeypatch.setattr(TraceProxy, 'post', post)


@pytest.mark.parametrize('bad_owner', [False, True])
def test_empty_identity_has_a_separate_actual_current_cart_route(candidate, monkeypatch, bad_owner):
    if not hasattr(candidate, 'VerificationFSM'): return
    world = RecordedTF6World()
    original = world.handle
    def handle(name, args):
        value = original(name, args)
        if name == 'inspect_cart' and not world.cart:
            if bad_owner: return {'history': [], 'current_state': {'unknown': True}}
        return value
    world.handle = handle
    description = next(t['function']['description'] for t in world.tools if t['function']['name'] == 'inspect_cart')
    def adapt(ctx, output):
        if ctx.get('tool', {}).get('name') == 'inspect_cart' and not world.cart:
            output.pop('cost', None)
            output['cart_identity'] = {'lines_path': ['history' if bad_owner else 'cart'], 'quote': description}
        return output
    transform_receipts(monkeypatch, adapt)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert bool(world.orders) is (not bad_owner), (world.calls, events)


@pytest.mark.parametrize('conflict,ordinary', [(False, False), (True, False), (False, True)])
def test_product_object_facts_remain_separate_from_selected_sku(candidate, monkeypatch, conflict, ordinary):
    field = 'model' if ordinary else '@product.model'
    row = product('p')
    row['attributes']['model'] = 'R-model'
    row['variants'] = [{'sku': 'one', 'price': 20, 'currency': 'credits', 'in_stock': True, 'attributes': {'model': 'Other'} if conflict else {}}]
    condition = {'id': 'model', 'field': field, 'op': 'eq', 'value': 'R-model', 'unit': '', 'hard': True, 'exact': True, 'quote': 'R-model'}
    world = World(products=[row], constraints=[condition])
    world.query = 'Buy one widget with R-model at most 100 credits.'
    _, events = run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=0))
    assert bool(world.purchases) is (not conflict and not ordinary), (world.calls, events)
    if world.purchases: assert chosen(world)['sku'] == 'one'


@pytest.mark.parametrize('mode', ['irrelevant', 'selected', 'reference', 'dominator', 'observation'])
def test_failed_evidence_blocks_only_its_actual_remaining_dependencies(candidate, monkeypatch, mode):
    rows = [product('a', price=30), product('b', price=40), product('c', price=20 if mode == 'dominator' else 50)]
    world = World(products=rows, approval=True, optimize=mode == 'dominator')
    target = 'a' if mode == 'selected' else 'c'
    if mode == 'reference':
        world.constraints.append({'id': 'reference', 'field': 'capacity', 'op': 'eq', 'value': 12, 'unit': '', 'hard': True, 'exact': True, 'quote': 'same capacity as c', 'reference': {'id': 'c', 'field': 'capacity'}})
        world.query += ' It needs the same capacity as c.'
    class Failed(TraceProxy):
        def output(self, payload):
            output = super().output(payload)
            ctx = json.loads(payload['messages'][-1]['content'])
            if mode != 'observation' and ctx.get('listing', {}).get('id') == target:
                output['relations'] = None
            if mode == 'observation' and ctx.get('observation', {}).get('id') == target:
                output['events'] = None
            return output
    _, events = run(candidate, monkeypatch, world, proxy=Failed)
    if mode == 'selected':
        # a was an early possible candidate, not a committed transaction. A
        # fully certified b is a legitimate independent terminal proposal.
        assert not world.purchases or chosen(world)['id'] != target, (world.calls, events)
    else:
        # R12: an unrelated fully bound ordinary read can be discharged
        # only after fresh selected proof; sideband/reference/objective debts survive.
        assert bool(world.purchases) is (mode in {'irrelevant', 'observation'}), (mode, world.calls, events)
        if world.purchases: assert chosen(world)['id'] == 'a'


@pytest.mark.parametrize('wording', ['Adds a variant to the cart.', 'Put a variant into the cart.', 'Add a specific variant to the basket.', 'Add a variant to the cart (multiple calls add more units).', 'Add multiple variants to the cart in one batch.', 'Add a variant to the cart (multiple units per call).'])
def test_quantity_capability_belongs_to_single_insertion_not_other_warnings(candidate, monkeypatch, wording):
    world = RecordedTF6World()
    next(t['function'] for t in world.tools if t['function']['name'] == 'add_to_cart')['description'] = wording
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert bool(world.orders) is ('batch' not in wording and 'per call' not in wording), (world.calls, events)
    if world.orders: assert sum(c['name'] == 'add_to_cart' for c in world.calls) == 1


@pytest.mark.parametrize('status,tail,declared', [('ok', False, True), ('pending', False, True), ('ok', True, True), ('ok', False, False)])
def test_structured_message_requires_exact_fresh_text_and_declared_receipt_status(candidate, monkeypatch, status, tail, declared):
    statement = 'reply is a fresh statement from the actual shopper.'
    receipt = 'status ok means completed delivery.'
    class Wrapped(World):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope['action']['name'] == 'AskShopper':
                result['observation'] = {'reply': 'Yes.', 'status': status}
                if tail: result['observation']['shopper_condition'] = 'It must arrive by Friday.'
                self.observations[-1] = copy.deepcopy(result['observation'])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = Wrapped(approval=True)
    next(t['function'] for t in world.tools if t['function']['name'] == 'AskShopper')['description'] += ' '+statement+' '+receipt
    def mutate(c):
        if declared:
            next(d for d in c['tools'] if d['role'] == 'message')['result_contract'] = {'shopper_path': ['reply'], 'shopper_quote': statement, 'transport_status': {'path': ['status'], 'quote': receipt, 'success_values': ['ok']}}
    _, events = run(candidate, monkeypatch, world, mutate)
    assert bool(world.purchases) is (declared and status == 'ok' and not tail), (world.calls, events)


@pytest.mark.parametrize('failures,status', [(2, None), (3, None), (2, 409)])
def test_environment_recovery_reuses_only_exact_deadline_bounded_envelope(candidate, monkeypatch, failures, status):
    world = World(approval=True)
    class Transport(TraceProxy):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.outstanding, self.timeouts = [], []
        def post_verbose(self, path, *, json_data):
            if path == '/environment/call' and json_data['step'] == 2:
                self.outstanding.append(copy.deepcopy(json_data))
                self.timeouts.append(self.timeout)
                if len(self.outstanding) <= failures:
                    return {'data': None, 'error': {'status': status}}
            return super().post_verbose(path, json_data=json_data)
    proxy, events = run(candidate, monkeypatch, world, proxy=Transport)
    assert len(proxy.outstanding) == (1 if status == 409 else 3)
    assert all(v == proxy.outstanding[0] for v in proxy.outstanding)
    assert all(0 < t <= 20 for t in proxy.timeouts)
    assert bool(world.purchases) is (failures == 2 and status is None), (world.calls, events)


@pytest.mark.parametrize('text', ["No, I'd rather not have that one.", 'Not this time, thanks.', "Nah — that's a pass.", "No, don't buy it."])
@pytest.mark.parametrize('tail', ['', ' It must arrive by Friday.'])
def test_refusal_act_is_not_a_condition_to_withdraw_but_independent_need_remains(candidate, monkeypatch, text, tail):
    initial = text+tail
    world = World(products=[product('a'), product('b', price=40)], approval=True)
    world.shopper = lambda m: initial if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Reply(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            ctx = json.loads(payload['messages'][-1]['content'])
            if ctx.get('reply') == initial:
                value.update(answers=[{'id': ctx['question']['id'], 'answer': False, 'quote': initial}], changes=[], conditions=[], source_clauses=[{'quote': initial.rstrip('.'), 'kind': 'answer', 'targets': [ctx['question']['id']]}], conditions_accounted=True)
            return value
    _, events = run(candidate, monkeypatch, world, proxy=Reply)
    assert bool(world.purchases) is (not tail), (world.calls, events)
    if world.purchases:
        assert chosen(world)['id'] == 'b'
        assert world.reply_count == 2
        assert not any('withdraw' in str(c['args']).lower() for c in world.calls)


def test_small_budget_completion_is_a_same_input_native_gain(candidate, monkeypatch, tmp_path):
    control = load_control(candidate, tmp_path)
    limit = 7 if hasattr(candidate, 'VerificationFSM') else 9
    old, _ = tf6(control, monkeypatch, limit=limit)
    current, events = tf6(candidate, monkeypatch, limit=limit)
    assert not old.orders and current.orders, (old.calls, current.calls, events)
    assert current.orders[-1]['sku'] == 'h1-r'
    assert sum(c['name'] == 'view' for c in current.calls) >= 2
    before = ast.dump(next(n for n in ast.parse(Path(control.__file__).read_text()).body if isinstance(n, ast.ClassDef) and n.name == 'InferenceModelPolicy'), include_attributes=False)
    after = ast.dump(next(n for n in ast.parse(Path(candidate.__file__).read_text()).body if isinstance(n, ast.ClassDef) and n.name == 'InferenceModelPolicy'), include_attributes=False)
    # R18 plan section 5 (user decision; notes/six-candidate-r18-remediation/model-policy-deltas.json): the InferenceModelPolicy AST may change
    # only for an authorised source (checkpoint.py reports it); the same-input native gain above stays asserted.
    source = 'implementations/single_precision/' + ('agent.py' if hasattr(candidate, 'VerificationFSM') else 'alternate.py')
    assert before == after or source in json.loads((ROOT / 'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']


@pytest.mark.parametrize('bad', ['criteria', 'transaction_target'])
def test_precise_typed_retry_can_recover_without_new_inference_budget(candidate, monkeypatch, bad):
    world = World(approval=True, replies=['Yes, please proceed.'])
    class Typed(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('previous_output') is None:
                if bad == 'criteria' and 'query' in context and 'tools' in context: value['objective']['criteria'] = None
                if bad == 'transaction_target' and 'reply' in context: value['transactions'] = [{'changes': [{'target': ['invalid'], 'quote': context['reply']}]}]
            return value
    client, events = run(candidate, monkeypatch, world, proxy=Typed)
    assert world.purchases, (world.calls, events)
    assert any('previous_output' in json.loads(p['messages'][-1]['content']) for p in client.requests)


def test_kind_case_and_terminal_question_mark_do_not_erase_a_real_clause(candidate, monkeypatch):
    world = World()
    world.query = 'Buy one red Widget at most 100 credits?'
    def mutate(c):
        c['items'][0]['kind'], c['items'][0]['quote'] = 'widget', 'Widget'
        c['clauses'] = [{'quote': world.query[:-1], 'kind': 'hard', 'targets': ['1', 'color', 'budget']}]
    _, events = run(candidate, monkeypatch, world, mutate)
    assert world.purchases, events


def test_retry_rechecks_deadline_without_issuing_a_new_action(candidate, monkeypatch):
    class Clock:
        value = 1000
        def monotonic(self): return self.value
        def sleep(self, seconds): self.value += seconds
    clock = Clock()
    monkeypatch.setattr(candidate, 'time', clock)
    world = World()
    class Expired(TraceProxy):
        attempts = []
        def post_verbose(self, path, *, json_data):
            if path == '/environment/call' and json_data['step'] == 2:
                self.attempts.append(copy.deepcopy(json_data))
                clock.value = 1269.5
                return {'data': None, 'error': {'status': None}}
            return super().post_verbose(path, json_data=json_data)
    proxy, events = run(candidate, monkeypatch, world, proxy=Expired)
    assert len(proxy.attempts) == 1 and not world.purchases
    assert len(world.calls) == 1


def test_fresh_proved_price_dominator_releases_staged_intention(candidate, monkeypatch):
    world = RecordedTF6World()
    world.query += ' Choose the cheapest unit price among the observed offers.'
    world.products[0]['variants'][0]['price'] = 400
    world.products[1]['variants'][0].update(price=420, options='red')
    world.products[2]['variants'][0]['price'] = 440
    original = world.handle
    def handle(name, args):
        value = original(name, args)
        if name == 'add_to_cart' and args['product_id'] == 'h1':
            world.products[0]['variants'][0]['price'] = 450
        return value
    world.handle = handle
    def adapt(ctx, output):
        if 'query' in ctx and 'tools' in ctx:
            output['objective'] = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'global': False, 'quote': 'cheapest unit price'}
        return output
    transform_receipts(monkeypatch, adapt)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert world.orders and world.orders[-1]['sku'] == 'h2-b', (world.calls, events)
    assert sum(c['name'] == 'add_to_cart' for c in world.calls) <= 2
