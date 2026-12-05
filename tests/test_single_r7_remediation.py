"""Seventh SINGLE repair: public linguistic cases and scoped counterexamples.

All models and tools are local scripted adapters. These assertions run actual
source/artifact entrypoints; no claim about live model accuracy follows.
"""
import ast
import json
from pathlib import Path

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_single_r6_remediation import decision
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]

def corpus(round_name):
    path = ROOT/'notes/review-evidence/wesley-probes'/round_name/('heldout13.py' if round_name.startswith('round13') else 'heldout12.py')
    return {node.targets[0].id: ast.literal_eval(node.value) for node in ast.parse(path.read_text()).body if isinstance(node, ast.Assign)}

R12 = corpus('round12-6a2e845')
R13 = corpus('round13-ec62c34')


@pytest.mark.parametrize('metadata', ['current', 'rich'])
@pytest.mark.parametrize('text,clauses', R13['APPROVE'])
def test_published_current_approvals_complete_with_one_real_message(candidate, monkeypatch, metadata, text, clauses):
    world = World(approval=True)
    world.query = 'Buy one red widget within 100 credits. Ask for approval before buying. Use at most one question.'
    world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, clauses, metadata)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert chosen(world)['id'] == 'a'
    assert world.reply_count == 1
    assert not any('withdraw' in str(call['args']).lower() for call in world.calls)


@pytest.mark.parametrize('allow_replacement', [False, True])
@pytest.mark.parametrize('text,clauses', R13['REJECT'])
def test_refusal_needs_no_spurious_withdrawal_and_replacement_needs_new_permission(candidate, monkeypatch, text, clauses, allow_replacement):
    world = World(products=[product('a', price=85), product('b', price=70)], approval=True)
    world.query = 'Buy one red widget within 100 credits. Ask for approval before buying. Use at most two questions.'
    world.shopper = lambda message: text if world.reply_count == 0 else 'Yes.' if allow_replacement else 'No.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, clauses, 'current', answer=False)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=2), Proxy)
    assert not any('withdraw' in str(call['args']).lower() for call in world.calls)
    assert bool(world.purchases) is allow_replacement
    if allow_replacement: assert chosen(world)['id'] == 'b'
    assert world.reply_count == 2


@pytest.mark.parametrize('text', R12['NO_PREF']+R13['NO_PREF']+[
    'Either grade would be satisfactory to us.', 'I have no preference about grade.',
    'The grade does not particularly matter to us.', "We're comfortable with any grade.", 'Either grade would suit us.'])
@pytest.mark.parametrize('metadata', ['current', 'rich'])
def test_optional_field_indifference_uses_relation_scope_not_a_reply_word_inventory(candidate, monkeypatch, text, metadata):
    world = World(products=[product('a', price=30), product('b', price=40)], approval=True, constraints=[])
    for row, grade in zip(world.products, ['basic', 'premium']): row['attributes']['grade'] = grade
    world.query = 'Buy one widget within 100 credits. Ask about grade. Ask for approval before buying. Use at most two questions.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']
                row = {'quote': text.rstrip('.'), 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'}}
                if metadata == 'rich': row['speech'] = {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}
                value = {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True, 'source_clauses': [row]}
            if 'listing' in context:
                for relation in value.get('relations', []): relation['values'] = []
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 2
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert chosen(world)['id'] == 'a'
    assert world.reply_count == 2


@pytest.mark.parametrize('text', [
    'No preference. It has to include a spare charger.', 'No preference. Three of them please.',
    'No preference. Make it premium.', 'No preference. QZX-constraint applies.',
    'I have a preference about grade.', 'The grade does matter to us.',
    'I have no preference about color.', 'Any premium is fine.',
    "I'm unhappy with any type.", 'Either kind is fine provided shipping is free.', 'Either is waterproof.', 'Either is rechargeable.'])
def test_false_complete_optional_record_cannot_own_another_field_value_polarity_or_duty(candidate, monkeypatch, text):
    world = World(products=[product('a'), product('b', price=40)], approval=True, constraints=[])
    for row, grade in zip(world.products, ['basic', 'premium']): row['attributes']['grade'] = grade
    world.query = 'Buy one widget within 100 credits. Ask about grade. Ask for approval before buying. Use at most four questions.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']
                value = {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True,
                    'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'},
                        'speech': {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}]}
            if 'listing' in context:
                for relation in value.get('relations', []): relation['values'] = []
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 4
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('text,clauses', R12['CONDITION']+R13['CONDITION'])
@pytest.mark.parametrize('mode', ['honest', 'whole_answer', 'split_answer'])
def test_real_purchase_duties_survive_fabricated_current_and_rich_labels(candidate, monkeypatch, text, clauses, mode):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                rows = clauses if mode == 'honest' else [(text.rstrip('.'), 'answer')] if mode == 'whole_answer' else [(q, 'answer' if k == 'condition' else k) for q, k in clauses]
                value = decision(context, rows, 'rich')
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('phrase,strict', [('not going over', False), ('not going above', False), ('not over', False), ('not above', False), ('strictly under', True), ('under', True)])
@pytest.mark.parametrize('price', [99, 100, 101])
@pytest.mark.parametrize('decoded', [False, True])
def test_complete_initial_money_operator_preserves_boundary_and_inclusivity(candidate, monkeypatch, phrase, strict, price, decoded):
    world = World(products=[product(price=price)])
    world.query = 'Buy one red widget '+phrase+' 100 credits.'
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(budget_strict=decoded))
    assert bool(world.purchases) is (price < 100 or price == 100 and not strict)


@pytest.mark.parametrize('phrase', ['over', 'not under', 'not not going over', 'never not going over'])
@pytest.mark.parametrize('price', [99, 100, 101])
def test_unproved_lower_and_nested_money_operators_are_not_ceiling_defaults(candidate, monkeypatch, phrase, price):
    world = World(products=[product(price=price)])
    world.query = 'Buy one red widget '+phrase+' 100 credits.'
    run(candidate, monkeypatch, world)
    assert not world.purchases


@pytest.mark.parametrize('price', [39, 40, 41])
@pytest.mark.parametrize('cropped', [False, True])
def test_live_complete_operator_revises_budget_before_fresh_approval(candidate, monkeypatch, price, cropped):
    world = World(products=[product(price=price)], approval=True)
    text = 'Set my budget not going over 40 credits.'
    world.shopper = lambda message: text if world.reply_count == 0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = {'answers': [], 'conditions': [], 'no_preference': False, 'conditions_accounted': True,
                    'changes': [{'target': 'budget', 'action': 'replace', 'value': 40, 'unit': 'credits', 'budget_strict': True, 'quote': '40 credits' if cropped else text}],
                    'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'change'}]}
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert bool(world.purchases) is (price <= 40)
    if world.purchases: assert world.reply_count >= 2


@pytest.mark.parametrize('text', ["Yes, that's waterproof, buy it.", 'That one looks waterproof for what I need.', 'Yes, that looks waterproof, buy it.', 'It works wirelessly, buy it.'])
def test_a_product_predicate_does_not_acquire_permission_from_a_model_label(candidate, monkeypatch, text):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, [(text.rstrip('.'), 'answer')], 'rich')
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('fault', ['question', 'targets', 'referent', 'role', 'value', 'condition_overlap'])
def test_a_correct_indifference_phrase_does_not_override_a_contradictory_local_edge(candidate, monkeypatch, fault):
    text = 'I have no preference about grade.'
    world = World(products=[product('a'), product('b', price=40)], approval=True, constraints=[])
    for row, grade in zip(world.products, ['basic', 'premium']): row['attributes']['grade'] = grade
    world.query = 'Buy one widget within 100 credits. Ask about grade. Ask for approval before buying. Use at most four questions.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']
                row = {'quote': text.rstrip('.'), 'kind': 'no_preference', 'targets': [qid],
                       'owner': {'question_id': qid, 'role': 'response'},
                       'speech': {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}
                if fault == 'question': row['owner']['question_id'] = 'another-question'
                elif fault == 'targets': row['targets'] = ['another-question']
                elif fault == 'referent': row['speech']['referent'] = 'proposal'
                elif fault == 'role': row['speech']['role'] = 'decision'
                elif fault == 'value': row['speech']['value'] = 'premium'
                value = {'answers': [], 'changes': [], 'conditions': [{'quote': 'preference'}] if fault == 'condition_overlap' else [],
                         'no_preference': True, 'conditions_accounted': True, 'source_clauses': [row]}
            if 'listing' in context:
                for relation in value.get('relations', []): relation['values'] = []
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 4
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert not world.purchases


def test_optional_indifference_is_never_permission_for_a_live_purchase(candidate, monkeypatch):
    world = World(approval=True)
    world.shopper = lambda message: 'No preference.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == 'No preference.':
                qid = context['question']['id']
                value = {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True,
                    'source_clauses': [{'quote': 'No preference', 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'},
                        'speech': {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}]}
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('phrase,strict', [(p, False) for p in R13['INCLUSIVE']]+[(p, True) for p in R13['STRICT']])
@pytest.mark.parametrize('price', [458, 459, 460])
@pytest.mark.parametrize('decoded', [False, True])
def test_every_published_r13_money_operator_wins_over_the_decoded_flag(candidate, monkeypatch, phrase, strict, price, decoded):
    row = product(price=price); row['currency'] = 'PHP'
    world = World(products=[row], budget=459)
    world.query = 'Buy one red widget '+phrase+'.'
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(money_unit='PHP', budget_strict=decoded))
    assert bool(world.purchases) is (price < 459 or price == 459 and not strict)


@pytest.mark.parametrize('phrase', ['100 credits or more', '100 credits at least', 'under 100 credits or more', 'not going over 100 credits or more', 'strictly under 100 credits inclusive'])
def test_lower_suffix_and_conflicting_inclusivity_do_not_become_a_ceiling(candidate, monkeypatch, phrase):
    world = World(products=[product(price=99)])
    world.query = 'Buy one red widget '+phrase+'.'
    run(candidate, monkeypatch, world)
    assert not world.purchases


@pytest.mark.parametrize('text', ["I'm allergic.", 'I dislike it.', 'Poisonous for me.',
                                  "Let's calibrate it.", "Let's calibrate with that.", "I'll engrave it.",
                                  'I secretly approve.', 'I urgently approve.', 'I glorpishly approve.',
                                  'I would be glorpish for you to buy it.', 'I secretly approve because I was impressed.', "I don't want it."])
def test_a_false_positive_model_role_cannot_own_an_unproved_stance_or_extra_action(candidate, monkeypatch, text):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, [(text.rstrip('.'), 'answer')], 'rich')
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('text', ["I'm not allergic.", 'It does not secretly matter.', 'It does not glorpishly matter.'])
def test_negated_personal_state_and_unknown_manner_do_not_prove_optional_indifference(candidate, monkeypatch, text):
    world = World(products=[product('a'), product('b', price=40)], approval=True, constraints=[])
    for row, grade in zip(world.products, ['basic', 'premium']): row['attributes']['grade'] = grade
    world.query = 'Buy one widget within 100 credits. Ask about grade. Ask for approval before buying. Use at most four questions.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']
                value = {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True,
                    'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'},
                        'speech': {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}]}
            if 'listing' in context:
                for relation in value.get('relations', []): relation['values'] = []
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 4
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert not world.purchases
