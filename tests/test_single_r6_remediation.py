"""Sixth SINGLE handoff repair: scripted actual-entrypoint contracts."""
import ast
import json
from pathlib import Path

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
R12 = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(
    (ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py').read_text()).body
    if isinstance(n, ast.Assign)}


def decision(context, clauses, metadata, answer=True):
    question = context['question']
    rows = []
    for quote, kind in clauses:
        row = {'quote': quote, 'kind': kind, 'targets': [question['id']] if kind == 'answer' else []}
        if metadata in {'owner', 'rich'}:
            row['owner'] = {'question_id': question['id'], 'role': 'response' if kind == 'answer' else 'explanation'}
        if metadata == 'rich' and kind == 'answer':
            row['speech'] = {'question_id': question['id'], 'role': 'decision', 'value': answer, 'referent': 'proposal', 'residual': []}
        rows.append(row)
    return {'answers': [{'id': question['id'], 'answer': answer, 'quote': context['reply']}],
            'changes': [], 'conditions': [], 'no_preference': False, 'conditions_accounted': True,
            'source_clauses': rows}


@pytest.mark.parametrize('metadata', ['current', 'owner', 'rich'])
@pytest.mark.parametrize('text,clauses', R12['APPROVE'])
def test_published_current_format_and_richer_approvals_are_direct(candidate, monkeypatch, metadata, text, clauses):
    world = World(approval=True); world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, clauses, metadata)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert chosen(world)['id'] == 'a'
    assert world.reply_count == 1
    assert not any('withdraw' in call['args'].get('message', '').lower() for call in world.calls)


@pytest.mark.parametrize('metadata', ['current', 'rich'])
@pytest.mark.parametrize('text', ["I'll select that.", 'Count us in.', 'Feels excellent to us.',
                                  "Let's proceed with this.", "I'm delighted with that."])
def test_contextual_decision_syntax_generalizes_without_courtesy_inventory(candidate, monkeypatch, metadata, text):
    world = World(approval=True); world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, [(text.rstrip('.'), 'answer')], metadata)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert chosen(world)['id'] == 'a'
    assert world.reply_count == 1


@pytest.mark.parametrize('metadata', ['omitted', 'current', 'rich'])
@pytest.mark.parametrize('text,clauses', R12['CONDITION'])
def test_published_new_duties_survive_complete_and_fabricated_answer_labels(candidate, monkeypatch, metadata, text, clauses):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                rows = [(q, 'answer' if k == 'condition' else k) for q, k in clauses]
                value = decision(context, rows, 'rich' if metadata == 'rich' else 'current')
                if metadata == 'omitted': value['source_clauses'] = []
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('fault', ['question', 'value', 'referent', 'unknown', 'residual', 'span'])
def test_same_call_semantic_record_is_not_self_authenticating(candidate, monkeypatch, fault):
    text = "I'll select that."
    world = World(approval=True); world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = decision(context, [(text.rstrip('.'), 'answer')], 'rich')
                row = value['source_clauses'][0]; semantic = row['speech']
                if fault == 'question': semantic['question_id'] = 'another-question'
                elif fault == 'value': semantic['value'] = False
                elif fault == 'referent': semantic['referent'] = 'another-product'
                elif fault == 'unknown': semantic['role'] = 'unknown'
                elif fault == 'residual': semantic['residual'] = ['unowned']
                elif fault == 'span': row['span'] = [1, len(text)-1]
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert not world.purchases


@pytest.mark.parametrize('metadata', ['omitted', 'current', 'rich'])
@pytest.mark.parametrize('reason,permitted', [
    ('The old one is too slow.', True), ('Our former device is unreliable.', True),
    ('My previous widget is noisy.', True), ('The new one is too slow.', False),
    ('The old one will be waterproof.', False), ('The old one is required.', False), ('The old one is too slow with a battery in the box.', False),
    ('The old one is too slow. Solar powered.', False), ('The old one is too slow and include a cable.', False)])
def test_present_prior_item_context_owns_only_its_committed_change(candidate, monkeypatch, metadata, reason, permitted):
    rows = [product('a', price=30), product('b', price=40)]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    text = 'Premium — '+reason
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']
                change = {'action': 'add', 'target': 'new:1:grade', 'field': 'grade', 'op': 'eq', 'value': 'premium', 'unit': '', 'hard': True, 'quote': 'Premium'}
                clauses = [] if metadata == 'omitted' else [
                    {'quote': 'Premium', 'kind': 'change', 'owner': {'question_id': qid, 'role': 'change', 'target': change['target']}},
                    {'quote': reason.rstrip('.'), 'kind': 'neutral', 'owner': {'question_id': qid, 'role': 'explanation', 'target': change['target']}}]
                if metadata == 'rich': clauses[1]['speech'] = {'question_id': qid, 'role': 'context', 'referent': 'previous_item', 'value': None, 'residual': []}
                value = {'answers': [], 'changes': [change], 'conditions': [], 'no_preference': False, 'conditions_accounted': True, 'source_clauses': clauses}
            if 'listing' in context:
                for relation in value.get('relations', []): relation['values'] = []
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 2 if permitted else 4
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    if permitted:
        assert chosen(world)['id'] == 'b'
        assert world.reply_count == 2
    else: assert not world.purchases


@pytest.mark.parametrize('text', ["No, I'm not fussy about that.", "I'm not particular about that.", "We're not fussy about that."])
@pytest.mark.parametrize('metadata', ['omitted', 'current', 'rich'])
def test_optional_indifference_is_bound_to_actual_field(candidate, monkeypatch, text, metadata):
    rows = [product('a'), product('b', price=40)]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']; row = {'quote': text.rstrip('.'), 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'}}
                if metadata == 'rich': row['speech'] = {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}
                value = {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True, 'source_clauses': [] if metadata == 'omitted' else [row]}
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 2
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert world.purchases
    assert world.reply_count == 2


@pytest.mark.parametrize('text', ["I'll select that. Solar powered.", "I'll select that, a matching fuse in the box.",
                                  "I'll select that. Two of them, actually.", "I'll select that. Blue.",
                                  "I'm unhappy with that.", "I'm displeased with that.", "I'm conditionally delighted with that.",
                                  'Wrap it.', 'Deliver it.'])
def test_fabricated_complete_semantics_cannot_erase_independent_duties_or_polarity(candidate, monkeypatch, text):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = decision(context, [(text.rstrip('.'), 'answer')], 'rich')
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('metadata', ['current', 'rich'])
@pytest.mark.parametrize('text', ['I am appalled by that.', 'It is awful.', 'Please repaint it.',
                                  'Buy it. Blue.', 'Buy it. Solar powered.', 'Buy it. A matching fuse in the box.',
                                  "I'll select that, it must work wirelessly."])
def test_source_role_never_absorbs_adverse_or_opaque_siblings(candidate, monkeypatch, metadata, text):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, [(text.rstrip('.'), 'answer')], metadata)
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('role', ['indifference', 'context'])
@pytest.mark.parametrize('fault', ['referent', 'value', 'duplicate'])
def test_bound_optional_and_context_records_reject_fabricated_edges(candidate, monkeypatch, role, fault):
    rows = [product('a'), product('b', price=40)]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    text = "I'm not fussy about that." if role == 'indifference' else 'Premium — the old one is too slow.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']; change = {'action': 'add', 'target': 'new:1:grade', 'field': 'grade', 'op': 'eq', 'value': 'premium', 'unit': '', 'hard': True, 'quote': 'Premium'}
                row = {'quote': text.rstrip('.') if role == 'indifference' else 'the old one is too slow', 'kind': 'no_preference' if role == 'indifference' else 'neutral',
                       'owner': {'question_id': qid, 'role': 'response' if role == 'indifference' else 'explanation'},
                       'speech': {'question_id': qid, 'role': role, 'value': None, 'referent': 'asked_field' if role == 'indifference' else 'previous_item', 'residual': []}}
                if role == 'context': row['owner']['target'] = change['target']
                if fault == 'referent': row['speech']['referent'] = 'another-product'
                elif fault == 'value': row['speech']['value'] = True
                value = {'answers': [], 'changes': [] if role == 'indifference' else [change], 'conditions': [], 'no_preference': role == 'indifference', 'conditions_accounted': True,
                         'source_clauses': [row, dict(row)] if fault == 'duplicate' else [row]}
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 2
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('steps', [30, 45])
def test_unchanged_unowned_root_has_one_recovery_despite_more_steps(candidate, monkeypatch, steps):
    text = "I'll select that. A matching fuse in the box."
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, [(text.rstrip('.'), 'answer')], 'rich')
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=steps)
    withdrawals = [c for c in world.calls if 'withdraw' in c['args'].get('message', '').lower()]
    assert len(withdrawals) == 1
    assert world.reply_count == 3
    assert not world.purchases


@pytest.mark.parametrize('text,clauses', R12['REJECT'])
@pytest.mark.parametrize('metadata', ['current', 'rich'])
def test_refusal_retains_polarity_under_scoped_handoff(candidate, monkeypatch, text, clauses, metadata):
    world = World(approval=True); world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = decision(context, clauses, metadata, answer=False)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert not world.purchases
    assert world.reply_count == 1


def test_optional_indifference_never_grants_purchase_permission(candidate, monkeypatch):
    rows = [product('a')]; rows[0]['attributes']['grade'] = 'basic'
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    text = "I'm not fussy about that."
    world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']
                value = {'answers': [{'id': qid, 'answer': True, 'quote': text}], 'changes': [], 'conditions': [],
                    'no_preference': True, 'conditions_accounted': True,
                    'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'no_preference',
                        'owner': {'question_id': qid, 'role': 'response'},
                        'speech': {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}]}
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 1
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy)
    assert not world.purchases
    assert world.reply_count <= 1


@pytest.mark.parametrize('metadata', ['current', 'rich'])
@pytest.mark.parametrize('text', ["I'm picky about that.", 'I have a preference.'])
def test_indifference_claim_cannot_reverse_explicit_preference_polarity(candidate, monkeypatch, metadata, text):
    row = product('a'); row['attributes']['grade'] = 'basic'
    world = World(products=[row], approval=True, constraints=[]); world.query += ' Ask about grade.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                qid = context['question']['id']; clause = {'quote': text.rstrip('.'), 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'}}
                if metadata == 'rich': clause['speech'] = {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}
                value = {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True, 'source_clauses': [clause]}
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 2
        contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('source_unit,decoded_unit', [('credits', 'credits'), ('CREDITS', 'credits'),
                                                      ('credits', 'CREDITS'), ('CREDITS', 'CREDITS')])
def test_money_revision_preserves_literal_unit_case_at_reply_boundary(candidate, monkeypatch, source_unit, decoded_unit):
    text = 'No. At most 35 '+source_unit+'.'
    world = World(products=[product('a', price=40), product('b', price=30)], approval=True)
    world.reply_changes[text] = [{'target': 'budget', 'action': 'replace', 'value': 35, 'unit': decoded_unit, 'quote': 'At most 35 '+source_unit}]
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'No.' if 'replace' in message.lower() or 'change' in message.lower() else 'Yes.'
    run(candidate, monkeypatch, world, proxy=TraceProxy, limit=38)
    if source_unit == decoded_unit == 'credits':
        assert chosen(world)['id'] == 'b'
        assert world.reply_count == 2
    elif source_unit != 'credits':
        assert not world.purchases
    elif world.purchases:
        # The exact real source independently states a tighter valid cap.
        # S0 can retain it through the condition parser despite rejecting the
        # decoder's unit; this does not authorize casefolding an actual unit.
        assert chosen(world)['id'] == 'b'
        assert any('30 credits' in c['args'].get('message', '') for c in world.calls)
