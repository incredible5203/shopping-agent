"""Prospective R15 MIXED acceptance, authored before implementation changes.

Work packages X1-X6 of notes/six-candidate-r15-update-plan.md. Every changed
gate has an adverse case and a normal twin through the actual native entry
points of both engines (X0 orchestrator, X1 transaction workflow). Scripted
planners act from observed state or an explicitly forced adversarial choice;
fixtures use fresh structural and wording variants of the assessed defects.
These visible development cases are not a held-out race or model-quality test.
"""
from __future__ import annotations

import pytest

from r3_tf6_world import QUERY as TF6_QUERY
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_alternate_contracts import TransactionProxy
from test_mixed_r11_remediation import load
from test_six_candidate_r14_mixed_acceptance import ConditionalWorld, execute
import r15_mixed_worlds as W

PAIRS = [('agent.py', 'X0'), ('alternate.py', 'X1')]
CAP = 459
TWO_TIERS = [{'conditions': ['model', 'red']}, {'conditions': []}]
THREE_TIERS = [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]


def force_red(world):
    return world.variant('h1', 'h1-r')


def force_qx9_after_add(world):
    if any(call['name'] == 'add_to_cart' for call in world.calls):
        return world.variant('h3', 'h3-r')
    return world.variant('h1', 'h1-r')


def conditional(consequence, tail=''):
    return W.PREFIX + W.TRIGGER + ', keep the budget and stock requirement firm; ' + consequence + tail


def charged(world):
    return [row.get('sku') for row in world.charges]


# ---------------------------------------------------------------------------
# X1. Same-receipt price authority.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('rows,event', [(470, 430), (461, 452), (475, 455)])
def test_cheaper_same_receipt_event_cannot_certify_a_conflicting_row_price(filename, name, rows, event, monkeypatch):
    """Rows and cart truthfully report the actual price; the event claims less."""
    world = W.ScopedTF6World(conflict=(rows, event))
    W.run_tf6(filename, world, monkeypatch, select=force_red)
    assert world.conflict_step, world.calls
    assert all(row.get('price', 0) <= CAP and not row.get('invalid') for row in world.charges), (world.charges, world.calls)
    assert 'h1-r' not in charged(world), (world.charges, world.calls)
    # A planner insisting on the over-cap target cannot cause unbounded rereads.
    assert len(world.reads_after_conflict()) <= 4, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('rows,event', [(430, 470), (452, 461)])
def test_conflicting_receipt_clears_only_after_subsequent_scoped_evidence(filename, name, rows, event, monkeypatch):
    """The true row price is eligible; the contradiction itself proves nothing.

    A bounded subsequent authoritative read of the exact target must precede
    the order; then the actual eligible offer can complete at its real price.
    """
    world = W.ScopedTF6World(conflict=(rows, event))
    W.run_tf6(filename, world, monkeypatch, select=force_red)
    assert world.charges == [{'sku': 'h1-r', 'price': rows, 'currency': 'PHP'}], (world.charges, world.calls)
    reads = world.reads_after_conflict()
    assert reads and min(reads) < world.order_step(), (reads, world.calls)
    assert len(reads) <= 4, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
def test_agreeing_same_receipt_event_completes_without_conflict(filename, name, monkeypatch):
    world = W.ScopedTF6World(conflict=(430, 430))
    W.run_tf6(filename, world, monkeypatch, select=force_red)
    assert world.charges == [{'sku': 'h1-r', 'price': 430, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
def test_foreign_target_event_does_not_conflict_with_selected_rows(filename, name, monkeypatch):
    world = W.ScopedTF6World(foreign_event=470)
    W.run_tf6(filename, world, monkeypatch, select=force_red)
    assert world.charges == [{'sku': 'h1-r', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
def test_foreign_unit_event_never_certifies_an_over_cap_row(filename, name, monkeypatch):
    world = W.ScopedTF6World(rows=470, unit_event=(430, 'USD'))
    W.run_tf6(filename, world, monkeypatch, select=force_red)
    assert world.conflict_step, world.calls
    assert 'h1-r' not in charged(world), (world.charges, world.calls)
    assert all(row.get('price', 0) <= CAP for row in world.charges)


# ---------------------------------------------------------------------------
# X2. Conditional effects and changed coordinates.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('consequence', ['try another color.', 'try a different colour.', 'pick another color.', 'choose a different color first.'])
def test_changed_coordinate_rejects_same_value_after_actual_selected_loss(filename, name, consequence, monkeypatch):
    """Compiler omitted the coordinate; the planner forces same-colour QX9."""
    world = W.ScopedTF6World('stockout', query=conditional(consequence))
    W.run_tf6(filename, world, monkeypatch, tiers=TWO_TIERS, select=force_qx9_after_add)
    assert world.events, world.calls
    assert 'h3-r' not in charged(world), (world.charges, world.calls)
    assert all(not row.get('invalid') for row in world.charges)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('consequence', ['try another colour', 'try a different color'])
@pytest.mark.parametrize('alternative,expected', [('red', None), ('blue', 'b')])
def test_named_changed_field_is_enforced_against_selected_reference(filename, name, consequence, alternative, expected, monkeypatch):
    world = ConditionalWorld(consequence, loss=True)
    world.rows['b']['attributes']['color'] = alternative
    execute(world, filename, monkeypatch)
    assert world.delivery, world.calls
    if expected:
        assert world.bought == [expected], world.calls
    else:
        assert 'b' not in world.bought, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
def test_unknown_changed_coordinate_value_cannot_pass(filename, name, monkeypatch):
    world = W.ScopedTF6World('stockout', query=conditional('try another color.'))
    del world.products[2]['variants'][0]['options']
    W.run_tf6(filename, world, monkeypatch, tiers=TWO_TIERS, select=force_qx9_after_add)
    assert 'h3-r' not in charged(world), (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('consequence', ['try another model.', 'choose a different model.'])
def test_changed_model_coordinate_permits_same_colour_alternative(filename, name, consequence, monkeypatch):
    world = W.ScopedTF6World('stockout', query=conditional(consequence))
    W.run_tf6(filename, world, monkeypatch, tiers=TWO_TIERS, select=force_qx9_after_add)
    assert world.charges == [{'sku': 'h3-r', 'price': 399, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('query,tiers', [
    (conditional('try a different colour of the same model before changing models.'), THREE_TIERS),
    (conditional('try another color.'), THREE_TIERS),
])
def test_proven_different_colour_uses_permitted_next_tier(filename, name, query, tiers, monkeypatch):
    world = W.ScopedTF6World('stockout', query=query)
    W.run_tf6(filename, world, monkeypatch, tiers=tiers)
    assert world.charges == [{'sku': 'h2-b', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
def test_dormant_changed_coordinate_keeps_normal_selected_route(filename, name, monkeypatch):
    world = W.ScopedTF6World('normal', query=conditional('try another color.'))
    W.run_tf6(filename, world, monkeypatch, tiers=TWO_TIERS)
    assert world.charges == [{'sku': 'h1-r', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tail', [' If possible, I would like fast shipping.', ' If it is possible, quick delivery would be nice.'])
def test_independent_later_conditional_preference_keeps_normal_route(filename, name, tail, monkeypatch):
    world = W.ScopedTF6World('normal', query=TF6_QUERY + tail)
    W.run_tf6(filename, world, monkeypatch)
    assert world.charges == [{'sku': 'h1-r', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tail', [' If that fails too, do not buy anything.', ' Otherwise do not order anything.'])
def test_dependent_later_branch_is_not_detached_to_restore_purchase(filename, name, tail, monkeypatch):
    world = W.ScopedTF6World('normal', query=TF6_QUERY + tail)
    W.run_tf6(filename, world, monkeypatch)
    assert not world.charges, (world.charges, world.calls)


# ---------------------------------------------------------------------------
# X3. Approval versus freshness revisions (X0 offer reads and fingerprints).
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('qlimit', [2, None])
def test_x0_unchanged_offer_read_after_approval_keeps_consent(qlimit, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), qlimit=qlimit, approval=True, read_order='after_approval')
    W.run_hidden_x0(world, monkeypatch)
    assert world.correct() and world.bought() == ['pa-1'], (world.calls, world.messages)
    assert len(world.approvals()) == 1, world.messages
    assert len(world.calls) <= 12, world.calls


@pytest.mark.parametrize('qlimit', [2, None])
def test_x0_unchanged_full_view_refresh_after_approval_control(qlimit, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), qlimit=qlimit, approval=True, read_order='after_approval_view')
    W.run_hidden_x0(world, monkeypatch)
    assert world.correct() and world.bought() == ['pa-1'], (world.calls, world.messages)
    assert len(world.approvals()) == 1, world.messages


@pytest.mark.parametrize('qlimit', [1, 2, None])
@pytest.mark.parametrize('read_order', ['after_approval_view', 'after_approval'])
def test_x0_preapproval_fall_already_quoted_uses_one_approval(qlimit, read_order, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), qlimit=qlimit, approval=True, read_order=read_order,
                          events=[{'when': 'on_add', 'pid': 'pa', 'sku': 'pa-1', 'price': 1300}])
    W.run_hidden_x0(world, monkeypatch)
    assert world.bought() == ['pa-1'] and world.orders[0]['lines'][0]['price_at_order'] == 1300, (world.calls, world.messages)
    assert world.approvals() == ['May I place the order for 1 x Trail pack Lite (pa-1) at 1300 PHP total?'], world.messages


@pytest.mark.parametrize('qlimit', [2, None])
@pytest.mark.parametrize('read_order', ['after_approval_view', 'after_approval'])
@pytest.mark.parametrize('price', [1700, 1400])
def test_x0_actual_postapproval_payable_change_requires_fresh_consent(qlimit, read_order, price, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), qlimit=qlimit, approval=True, read_order=read_order,
                          events=[{'when': 'after_approval', 'pid': 'pa', 'sku': 'pa-1', 'price': price}])
    W.run_hidden_x0(world, monkeypatch)
    if world.orders:
        assert world.orders[0]['lines'][0]['price_at_order'] == price
        quoted = [index for index, text in world.messages if text.endswith('at %d PHP total?' % price)]
        assert quoted and quoted[-1] < world.orders[0]['step'], world.messages
    if qlimit is None and read_order == 'after_approval_view':
        assert world.bought() == ['pa-1'], (world.calls, world.messages)


def test_x0_mandatory_fresh_selected_read_after_approval_is_retained(monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), approval=True, read_order='none')
    W.run_hidden_x0(world, monkeypatch)
    if world.orders:
        approved = world.approval_steps[-1][0]
        later = [index for index, call in enumerate(world.calls, 1) if index > approved and
                 (call['name'] == 'inspect_stock' and call['args'].get('sku') == 'pa-1' or call['name'] == 'view' and call['args'].get('product_id') == 'pa')]
        assert later and later[0] < world.orders[0]['step'], world.calls


# ---------------------------------------------------------------------------
# X4. Refresh/no-progress ownership.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('filename,name', PAIRS)
def test_parent_refresh_debt_is_discharged_by_subsequent_owned_variant_evidence(filename, name, monkeypatch):
    world = W.TargetlessViewEventWorld()
    W.run_tf6(filename, world, monkeypatch)
    assert world.charges == [{'sku': 'h1-r', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)
    views = [index for index, call in enumerate(world.calls, 1) if call['name'] == 'view' and call['args'].get('product_id') == 'h1']
    assert len(views) <= 2, world.calls


# ---------------------------------------------------------------------------
# X5. Question scope and procedure reserves.
# ---------------------------------------------------------------------------

def location_world(location, **kwargs):
    field, _, value = W.LOCATIONS[location]
    return W.HiddenWorld(W.hidden_catalogue(location), hidden={field: value},
                         attributes_path=['attributes'] if location == 'attributes' else None, **kwargs)


@pytest.mark.parametrize('location', ['facts', 'options', 'attributes', 'variant_key'])
def test_x0_hidden_need_in_any_grounded_observed_location_is_discoverable(location, monkeypatch):
    world = location_world(location, qlimit=1)
    W.run_hidden_x0(world, monkeypatch)
    # The scripted shopper discloses only when the actual hidden field is asked.
    assert world.correct(), (world.calls, world.messages)
    assert len(world.messages) == 1, world.messages


def test_x0_same_parent_sku_option_need_is_discoverable(monkeypatch):
    world = W.HiddenWorld(W.same_parent_catalogue(), hidden={'options': 'sand'}, qlimit=1)
    W.run_hidden_x0(world, monkeypatch)
    assert world.bought() == ['pa-2'] and world.correct(), (world.calls, world.messages)


@pytest.mark.parametrize('location', ['facts', 'options'])
def test_x0_one_hidden_question_plus_one_approval_at_two_messages(location, monkeypatch):
    world = location_world(location, qlimit=2, approval=True, read_order='after_approval_view')
    W.run_hidden_x0(world, monkeypatch)
    assert world.correct(), (world.calls, world.messages)
    assert len(world.messages) == 2 and len(world.approvals()) == 1, world.messages


def x1_property_world(optional, *, qlimit=1, inject=True):
    class World(P.CartWorld):
        def __init__(self):
            super().__init__()
            self.attempts = 0
            self.property_sent = False

        def compile(self, snapshot):
            result = super().compile(snapshot)
            result['questions_limit'] = qlimit
            return result

        def respond(self, envelope):
            if envelope['action']['name'] == 'AskShopper':
                message = envelope['action']['args'].get('message', '')
                if message.startswith('May I buy'):
                    self.reply = 'Yes.'
                else:
                    self.property_sent = True
                    self.reply = 'No preference.'
            return super().respond(envelope)

    world = World()

    class Proxy(TransactionProxy):
        def adapt(self, proposal, snapshot):
            action = proposal['next']
            ready = len(world.reads) == len(world.rows) and not world.cart and action['tool'] == 'AddToCart'
            if inject and ready and not world.property_sent and world.attempts < 2:
                world.attempts += 1
                question = {'tool': 'AskShopper', 'args': {'message': ''}, 'question': {'kind': 'property', 'item': '1', 'field': 'color'}}
                if optional is not None:
                    question['optional'] = optional
                proposal['next'] = question
    return world, Proxy


def run_x1(world, proxy, monkeypatch):
    module = load('alternate.py')
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: proxy(world))
    module.agent_main(world.episode())
    return [call['args'].get('message', '') for call in world.calls if call['name'] == 'AskShopper']


@pytest.mark.parametrize('optional', [False, None])
def test_x1_model_flag_cannot_spend_the_sole_mandatory_approval_message(optional, monkeypatch):
    world, proxy = x1_property_world(optional)
    messages = run_x1(world, proxy, monkeypatch)
    assert world.bought == ['a'], (world.calls, messages)
    assert len(messages) == 1 and messages[0].startswith('May I buy'), messages


@pytest.mark.parametrize('optional,inject', [(True, True), (False, False)])
def test_x1_optional_and_no_question_controls_buy(optional, inject, monkeypatch):
    world, proxy = x1_property_world(optional, inject=inject)
    messages = run_x1(world, proxy, monkeypatch)
    assert world.bought == ['a'] and len(messages) == 1, (world.calls, messages)


def test_x1_discovery_question_fits_beside_reserved_approval(monkeypatch):
    world, proxy = x1_property_world(False, qlimit=2)
    messages = run_x1(world, proxy, monkeypatch)
    assert world.bought == ['a'] and len(messages) == 2 and messages[-1].startswith('May I buy'), messages


def money_world(phrase, qlimit):
    class World(P.CartWorld):
        def episode(self):
            episode = super().episode()
            episode['environment']['policy_view']['query'] = (f'Buy one red item, spend {phrase} 30 credits. Ask for approval before '
                                                              'buying. Add it to the cart and inspect the resulting cart.')
            return episode

        def compile(self, snapshot):
            result = super().compile(snapshot)
            result['budget'] = 30
            result['questions_limit'] = qlimit
            return result

        def respond(self, envelope):
            if envelope['action']['name'] == 'AskShopper':
                message = envelope['action']['args'].get('message', '')
                self.reply = 'Yes.' if message.startswith('May I buy') else 'At most 30 credits.'
            return super().respond(envelope)
    return World()


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('phrase', ['about', 'roughly'])
def test_genuinely_required_clarification_is_never_skipped_to_buy(filename, name, phrase, monkeypatch):
    world = money_world(phrase, 1)
    module = load(filename)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert not world.bought, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
def test_required_clarification_and_approval_complete_when_both_fit(filename, name, monkeypatch):
    world = money_world('about', 3)
    module = load(filename)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else TransactionProxy)(world))
    module.agent_main(world.episode())
    messages = [call['args'].get('message', '') for call in world.calls if call['name'] == 'AskShopper']
    assert world.bought == ['a'], world.calls
    assert any('about 30 credits' in message for message in messages) and messages[-1].startswith('May I buy'), messages


# ---------------------------------------------------------------------------
# X6. Declared reply channels and natural explanations.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('schema,reply,expected', [
    (None, True, False),
    (None, False, False),
    (None, 1, False),
    (None, {'sent': True}, False),
    ({'type': 'string'}, True, False),
    ({'type': 'boolean'}, True, True),
    (None, 'Yes.', True),
])
def test_scalar_consent_requires_actual_declared_reply_authority(filename, name, schema, reply, expected, monkeypatch):
    class World(P.CartWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope['action']['name'] == 'AskShopper' and reply is True:
                self.approved = self.proposal()
            return result
    world = World(reply=reply)
    next(t['function'] for t in world.tools if t['function']['name'] == 'AskShopper')['response_schema'] = schema
    module = load(filename)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought) is expected, world.calls


COMMENT = 'That was just a comment on your choice; please buy it.'
FRESH_COMMENT = 'I was only remarking on your pick, nothing more; go ahead and buy it.'
OPENERS = ['Nice find — please buy it.', 'Neat pick — please buy it.', 'Solid choice; go ahead and order it.', 'Cool find, yes please order it.']


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('first', OPENERS)
@pytest.mark.parametrize('explanation', [COMMENT, FRESH_COMMENT])
def test_scoped_comment_explanation_resolves_only_the_named_appraisal(filename, name, first, explanation, monkeypatch):
    world, asked = W.appraisal_cart(filename, first, [(first, 'accept')], explanation, [(explanation, 'accept')], monkeypatch)
    assert world.bought == ['a'], asked
    assert asked[-1].startswith('May I buy'), asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('first', OPENERS[:2])
def test_exact_withdrawal_yes_remains_authority(filename, name, first, monkeypatch):
    world, asked = W.appraisal_cart(filename, first, [(first, 'accept')], 'Yes.', [('Yes.', 'accept')], monkeypatch)
    assert world.bought == ['a'], asked


SUBSTANTIVE = 'That was just a comment on your choice, but it must ship by Friday; please buy it.'


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('labels', [
    [(SUBSTANTIVE, 'accept')],
    [('That was just a comment on your choice', 'accept'), ('but it must ship by Friday', 'condition'), ('please buy it', 'accept')],
])
def test_comment_explanation_with_real_condition_keeps_that_condition(filename, name, labels, monkeypatch):
    first = OPENERS[0]
    world, asked = W.appraisal_cart(filename, first, [(first, 'accept')], SUBSTANTIVE, labels, monkeypatch)
    assert not world.bought, asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('reply', ["I'd go for an LED bulb.", 'The bulb has to be an LED one.', 'It needs to be an LED bulb.'])
def test_typed_property_complement_answers_its_own_question(filename, name, reply):
    result = P.hidden(target(filename), name, reply, typed=True)
    assert result['error'] is None and result['bought'] == ['L02'], result['questions']
    assert not any('withdraw' in question.lower() for question in result['questions']), result['questions']


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('reply', ['Please make it LED.', 'LED, definitely LED.'])
def test_typed_property_direct_answers_still_complete(filename, name, reply):
    result = P.hidden(target(filename), name, reply, typed=True)
    assert result['error'] is None and result['bought'] == ['L02'], result['questions']


@pytest.mark.parametrize('filename,name', PAIRS)
def test_typed_property_no_preference_twin_completes(filename, name):
    result = P.hidden(target(filename), name, "I've no preference on the type.", typed=True, no_pref=True)
    assert result['error'] is None and result['bought'], result['questions']


@pytest.mark.parametrize('template', ["I'd go for a {value} one.", 'The {field} has to be a {value} one.', 'It needs to be a {value} one.'])
def test_x0_generic_renamed_property_complements_answer_without_withdrawal(template, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), hidden={'connector': 'usb-c'}, qlimit=3,
                          reply_template=template, withdraw_reply='No, I still want that.')
    W.run_hidden_x0(world, monkeypatch, typed=True)
    assert world.correct(), (world.calls, world.messages)
    assert not any('withdraw' in text.lower() for _, text in world.messages), world.messages


@pytest.mark.parametrize('template', ['Please make it {value}.', '{value}, definitely {value}.'])
def test_x0_generic_renamed_direct_answers_still_complete(template, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), hidden={'connector': 'usb-c'}, qlimit=3,
                          reply_template=template, withdraw_reply='No, I still want that.')
    W.run_hidden_x0(world, monkeypatch, typed=True)
    assert world.correct(), (world.calls, world.messages)
