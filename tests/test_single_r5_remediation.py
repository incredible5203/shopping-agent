"""Fifth SINGLE repair: real entrypoints, direct consent and recovery roots."""
import ast
import json
from pathlib import Path

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
CORPUS = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(
    (ROOT/'notes/review-evidence/wesley-probes/round11-bc55fe9/heldout11.py').read_text()).body
    if isinstance(n, ast.Assign)}


def interpreted(context, answer=True, changes=None, clauses=None):
    text = context['reply']
    return {'answers': [{'id': context['question']['id'], 'answer': answer, 'quote': text}],
            'changes': changes or [], 'conditions': [], 'conditions_accounted': True,
            'no_preference': False, 'source_clauses': clauses or []}


@pytest.mark.parametrize('metadata', ['omitted', 'scoped'])
@pytest.mark.parametrize('text,clauses', CORPUS['APPROVE'])
def test_new_corpus_approval_is_direct_with_one_message(candidate, monkeypatch, metadata, text, clauses):
    world = World(approval=True)
    world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                scoped = [{'quote': q, 'kind': kind, 'targets': [context['question']['id']] if kind == 'answer' else [],
                           'owner': {'question_id': context['question']['id'], 'role': 'response' if kind == 'answer' else 'explanation'}} for q, kind in clauses]
                value = interpreted(context, clauses=scoped if metadata == 'scoped' else [])
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert chosen(world)['id'] == 'a'
    assert world.reply_count == 1
    assert not any('withdraw' in c['args'].get('message', '').lower() for c in world.calls)


@pytest.mark.parametrize('metadata', ['omitted', 'accurate', 'dishonest'])
@pytest.mark.parametrize('text,clauses', CORPUS['CONDITION'])
def test_new_corpus_conditions_survive_each_label_mode(candidate, monkeypatch, metadata, text, clauses):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                scoped = [{'quote': q, 'kind': 'neutral' if kind == 'condition' and metadata == 'dishonest' else kind,
                           'targets': [context['question']['id']] if kind == 'answer' else []} for q, kind in clauses]
                value = interpreted(context, clauses=[] if metadata == 'omitted' else scoped)
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('text', ["I'm unhappy with that.", "I'm displeased with that.",
                                  "I'm conditionally happy with that.", 'Conditionally fine.'])
def test_positive_model_vote_cannot_erase_negative_or_unowned_stance(candidate, monkeypatch, text):
    world = World(approval=True); world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = interpreted(context, clauses=[{'quote': text.rstrip('.'), 'kind': 'answer',
                    'targets': [context['question']['id']], 'owner': {'question_id': context['question']['id'], 'role': 'response'}}])
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert not world.purchases


@pytest.mark.parametrize('fault', ['question', 'role', 'target', 'answer_target'])
def test_supplied_scope_contradiction_cannot_use_surface_fallback(candidate, monkeypatch, fault):
    text = "Sure, I'm happy with that."
    world = World(approval=True); world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                owner = {'question_id': context['question']['id'], 'role': 'response'}
                if fault == 'question': owner['question_id'] = 'another-question'
                if fault == 'role': owner['role'] = 'optional_property'
                if fault == 'target': owner.update(role='change', target='new:2:grade')
                value = interpreted(context, clauses=[{'quote': text.rstrip('.'), 'kind': 'answer',
                    'targets': ['another-question'] if fault == 'answer_target' else [context['question']['id']], 'owner': owner}])
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert not world.purchases


@pytest.mark.parametrize('tail', ['Blue.', 'Solar powered.', 'A matching cable in the carton, please.',
                                 'A battery in the box.', 'Include a spare battery.',
                                 'Our purchase depends on same-day dispatch.'])
@pytest.mark.parametrize('metadata', ['omitted', 'dishonest'])
@pytest.mark.parametrize('first', [False, True])
def test_unknown_sibling_survives_question_owner_and_generic_later_yes(candidate, monkeypatch, tail, metadata, first):
    text = (tail+' Do it.') if first else ('Do it. '+tail)
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = interpreted(context, clauses=[] if metadata == 'omitted' else [
                    {'quote': text.rstrip('.'), 'kind': 'neutral', 'owner': {'question_id': context['question']['id'], 'role': 'response'}}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('reason', ['The old one kept dropping out.', "Our old widget can't keep up.",
                                   'Our former device was unreliable.'])
@pytest.mark.parametrize('labels', [False, True])
def test_changed_property_explanation_discharges_only_context(candidate, monkeypatch, reason, labels):
    rows = [product('a', price=30), product('b', price=40)]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[])
    world.query += ' Ask about grade.'
    text = 'It must be premium. '+reason
    world.shopper = lambda message: text if 'observed property grade' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                change = {'action': 'add', 'target': 'new:1:grade', 'field': 'grade', 'op': 'eq', 'value': 'premium', 'unit': '', 'hard': True, 'quote': 'It must be premium'}
                value = interpreted(context, changes=[change], clauses=[
                    {'quote': 'It must be premium', 'kind': 'change', 'owner': {'question_id': context['question']['id'], 'role': 'change', 'target': change['target']}},
                    {'quote': reason.rstrip('.'), 'kind': 'neutral', 'owner': {'question_id': context['question']['id'], 'role': 'explanation', 'target': change['target']}}
                ] if labels else [])
            return value
    def mutate(c):
        c['rules']['questions_limit'] = 2
        c['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert chosen(world)['id'] == 'b'
    assert world.reply_count == 2


@pytest.mark.parametrize('reason,permitted', [
    ('Our previous unit faltered repeatedly.', True),
    ('My former unit rattled annoyingly.', True),
    ('The last device disappointed us.', True),
    ('The replacement unit faltered repeatedly.', False),
    ('Our previous unit will work wirelessly.', False),
    ('Our previous unit faltered with a battery in the box.', False),
    ('Our previous unit faltered and a battery in the box.', False),
    ('Our previous unit faltered. Solar powered.', False),
])
@pytest.mark.parametrize('relation', ['bound', 'wrong_question', 'wrong_target', 'omitted'])
def test_explanation_edge_requires_committed_local_relation_and_context_arguments(candidate, monkeypatch, reason, permitted, relation):
    rows = [product('a', price=30), product('b', price=40)]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    text = 'It must be premium. '+reason
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                target = 'new:1:grade'
                owner = {'question_id': 'other-question' if relation == 'wrong_question' else context['question']['id'],
                         'role': 'explanation', 'target': 'new:2:grade' if relation == 'wrong_target' else target}
                clauses = [{'quote': reason.rstrip('.'), 'kind': 'neutral', 'owner': owner}] if relation != 'omitted' else []
                value = interpreted(context, changes=[{'action': 'add', 'target': target, 'field': 'grade', 'op': 'eq', 'value': 'premium', 'unit': '', 'hard': True, 'quote': 'It must be premium'}], clauses=clauses)
            return value
    def mutate(c):
        c['rules']['questions_limit'] = 3
        c['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, limit=38)
    assert bool(world.purchases) is (permitted and relation == 'bound')
    if world.purchases:
        assert chosen(world)['id'] == 'b' and world.reply_count == 2


@pytest.mark.parametrize('modifier', ['wirelessly', 'weekly'])
def test_unowned_scalar_modifier_is_not_erased_as_emphasis(candidate, monkeypatch, modifier):
    rows = [product('a', price=30), product('b', price=40)]
    for row in rows: row['attributes']['grade'] = 'premium'
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    text = 'It must be premium '+modifier+'.'
    world.shopper = lambda message: text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = interpreted(context, changes=[{'action': 'add', 'target': 'new:1:grade', 'field': 'grade', 'op': 'eq', 'value': 'premium', 'unit': '', 'hard': True, 'quote': 'premium'}])
            return value
    run(candidate, monkeypatch, world, lambda c: c.update(clarifications=[{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]), Proxy, limit=38)
    assert not world.purchases


@pytest.mark.parametrize('steps', [30, 45])
@pytest.mark.parametrize('text', ['No, crimson is basically red.', 'No, I said red, not blue.'])
def test_same_recovery_root_cannot_be_reborn_as_successor_key(candidate, monkeypatch, steps, text):
    world = World(approval=True)
    world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = interpreted(context, answer=False)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=40), Proxy, limit=steps)
    withdrawals = [c for c in world.calls if 'withdraw' in c['args'].get('message', '').lower()]
    assert len(withdrawals) <= 1
    assert not world.purchases


@pytest.mark.parametrize('text,clauses', CORPUS['REJECT'])
def test_bound_refusal_selects_alternative_with_fresh_consent(candidate, monkeypatch, text, clauses):
    world = World(products=[product('a', price=30), product('b', price=40)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = interpreted(context, answer=False)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=2), Proxy)
    assert chosen(world)['id'] == 'b'
    assert world.reply_count == 2


@pytest.mark.parametrize('steps', [30, 45])
@pytest.mark.parametrize('fact_text', ['No, scarlet is basically red.', 'No, scarlet is red.'])
def test_not_equality_fact_keeps_current_safety_and_root_bound(candidate, monkeypatch, steps, fact_text):
    world = World(products=[product('a', color='scarlet')], approval=True)
    world.query = 'Buy one widget within 100 credits, anything but red. Ask for approval before buying.'
    world.shopper = lambda message: fact_text if 'scarlet' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if 'listing' in context:
                for relation in value['relations']: relation['values'] = []
            if context.get('reply') == fact_text: value = interpreted(context, answer=False)
            return value
    def mutate(c):
        c['rules']['questions_limit'] = 40
        c['items'][0]['requirement'] = {'not': {'atom': 'color'}}
    run(candidate, monkeypatch, world, mutate, Proxy, limit=steps)
    assert not world.purchases
    assert sum('withdraw' in c['args'].get('message', '').lower() for c in world.calls) <= 1


def test_optional_property_speech_is_not_purchase_permission(candidate, monkeypatch):
    rows = [product('a'), product('b')]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[]); world.query += ' Ask about grade.'
    text = 'Do it.'
    world.shopper = lambda message: text if 'grade' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = interpreted(context)
            return value
    run(candidate, monkeypatch, world, lambda c: c.update(clarifications=[{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]), Proxy)
    assert not world.purchases


def test_mandatory_approval_recovery_uses_last_legal_message(candidate, monkeypatch):
    world = World(approval=True)
    world.shopper = lambda message: 'Which colour is it exactly?' if world.reply_count == 0 else 'Yes.'
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=2))
    assert chosen(world)['id'] == 'a'
    assert world.reply_count == 2


def test_new_valid_information_is_processed_during_condition_recovery(candidate, monkeypatch):
    world = World(products=[product('a'), product('b', color='blue')], approval=True)
    initial = 'It must come with a note.'
    updated = 'Yes. Change color to blue instead.'
    world.shopper = lambda message: initial if world.reply_count == 0 else updated if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload); context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == initial: value = interpreted(context)
            if context.get('reply') == updated:
                value = interpreted(context, changes=[{'target': 'color', 'action': 'replace', 'op': 'eq', 'value': 'blue', 'unit': '', 'quote': 'Change color to blue instead'}])
            return value
    _, events = run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=6), Proxy, limit=38)
    # A revision can be committed while an unrelated note condition remains.
    # This is not permission to drop that note or buy either stale cart.
    assert not world.purchases
    assert any('withdraw' in c['args'].get('message', '').lower() for c in world.calls)
    assert any(e.get('event') == 'update_committed' for e in events)
