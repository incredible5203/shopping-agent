"""Fourth repair: actual-entrypoint source ownership and monetary boundaries.

The published corpus is now development evidence. Literal fixture data stays in
this test; the independently authored miners do not import a reply inventory.
"""
import ast
import json
from pathlib import Path

import pytest

from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / 'notes/review-evidence/wesley-probes/round10-06c1461/heldout10.py'
CORPUS = {node.targets[0].id: ast.literal_eval(node.value)
          for node in ast.parse(CORPUS_PATH.read_text()).body
          if isinstance(node, ast.Assign)}
PUBLISHED_REPLIES = [(group, reply, clauses) for group in ('APPROVE', 'CONDITION', 'REJECT')
                     for reply, clauses in CORPUS[group]]


def response(context, text, answer=True, changes=None, no_preference=False, clauses=None):
    value = {'answers': [{'id': context['question']['id'], 'answer': answer, 'quote': text}],
             'changes': changes or [], 'conditions': [], 'conditions_accounted': True,
             'no_preference': no_preference}
    if clauses is not None:
        value['source_clauses'] = clauses
    return value


@pytest.mark.parametrize('metadata', ['omitted', 'accurate', 'neutral'])
@pytest.mark.parametrize('group,text,clauses', PUBLISHED_REPLIES)
def test_newly_published_reply_corpus(candidate, monkeypatch, metadata, group, text, clauses):
    world = World(products=[product('a', price=30), product('b', price=40)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No. Keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                rows = None if metadata == 'omitted' else [
                    {'quote': quote, 'kind': 'neutral' if kind == 'condition' and metadata == 'neutral' else kind}
                    for quote, kind in clauses]
                value = response(context, text, group != 'REJECT', clauses=rows)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=3), Proxy)
    assert bool(world.purchases) is (group != 'CONDITION')
    if world.purchases:
        assert chosen(world)['id'] == ('b' if group == 'REJECT' else 'a')
        assert world.reply_count == (2 if group == 'REJECT' else 1)


NEW_DUTIES = [
    'I urgently need it to be gift-boxed.',
    'I also need a gift box.',
    'Gift boxing is a requirement.',
    'Include a handwritten note.',
    'Enclose a handwritten note.',
    'Kindly attach a return label.',
    'A protective sleeve, please.',
    'I insist on a handwritten note.',
    'My condition is tamper-evident sealing.',
    'Our purchase depends on same-day dispatch.',
]


@pytest.mark.parametrize('metadata', ['omitted', 'neutral'])
@pytest.mark.parametrize('channel', ['approval', 'property', 'no_preference', 'fact'])
@pytest.mark.parametrize('duty', NEW_DUTIES)
def test_independent_sibling_duty_has_no_answer_or_tuple_owner(candidate, monkeypatch, metadata, channel, duty):
    rows = [product('a', color='scarlet' if channel == 'fact' else 'red', price=30), product('b', price=40)]
    if channel == 'fact': rows = rows[:1]
    for row, grade in zip(rows, ['basic', 'premium']): row['attributes']['grade'] = grade
    world = World(products=rows, approval=True, constraints=[] if channel in {'property', 'no_preference'} else None)
    if channel in {'property', 'no_preference'}: world.query += ' Ask about grade.'
    head = {'approval': 'Yes.', 'property': 'It must be premium.',
            'no_preference': "Doesn't matter to me.", 'fact': 'No, scarlet is red.'}[channel]
    text = head+' '+duty
    def shopper(message):
        target = ('May I buy' in message if channel == 'approval' else
                  'counts as' in message if channel == 'fact' else
                  'observed property grade' in message or 'What grade' in message)
        if target and not getattr(world, 'gave_reply', False):
            world.gave_reply = True
            return text
        return 'No. Keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if channel == 'fact' and 'listing' in context:
                for relation in value['relations']: relation['values'] = []
            if context.get('reply') == text:
                changes = ([{'action': 'add', 'target': 'new:1:grade', 'field': 'grade',
                             'op': 'eq', 'value': 'premium', 'unit': '', 'hard': True,
                             'quote': 'It must be premium'}] if channel == 'property' else [])
                clauses = None if metadata == 'omitted' else [
                    {'quote': head.rstrip('.'), 'kind': 'change' if changes else 'answer'},
                    {'quote': duty.rstrip('.'), 'kind': 'neutral'}]
                value = response(context, text, changes=changes, no_preference=channel == 'no_preference', clauses=clauses)
            return value
    def mutate(contract):
        contract['rules']['questions_limit'] = 4
        if channel in {'property', 'no_preference'}:
            contract['clarifications'] = [{'item': '1', 'field': 'grade', 'hint_quote': 'grade'}]
    run(candidate, monkeypatch, world, mutate, Proxy, 36)
    assert getattr(world, 'gave_reply', False)
    assert not world.purchases


@pytest.mark.parametrize('text', ['Gift boxing, please. Yes.', 'A handwritten note, please. Yes.',
                                  'Attach a return label. Yes.', 'My condition is gift boxing. Yes.'])
def test_first_position_cannot_supply_a_speech_owner(candidate, monkeypatch, text):
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No. Keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, clauses=[{'quote': text.rstrip('.'), 'kind': 'neutral'}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize('tail', ['I need it.', 'I urgently need it.', 'I appreciate the note.',
                                  'My old one kept breaking.', 'It has to be red.', 'Buy it.'])
def test_benign_explanation_or_retained_predicate_owns_only_itself(candidate, monkeypatch, tail):
    text = 'Yes. '+tail
    world = World(approval=True)
    world.shopper = lambda message: text
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = response(context, text)
            return value
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(questions_limit=1), Proxy)
    assert chosen(world)['id'] == 'a' and world.reply_count == 1


@pytest.mark.parametrize('withdraw', [False, True])
def test_exact_withdrawal_releases_only_the_pending_duty(candidate, monkeypatch, withdraw):
    text = 'Yes. Attach a return label.'
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else ('Yes.' if withdraw else 'No. Keep that condition.') if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text: value = response(context, text)
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is withdraw
    if withdraw: assert world.reply_count >= 3


OPERATORS = [(phrase.replace('459 PHP', '100 credits'), False) for phrase in CORPUS['INCLUSIVE']] + [
    (phrase.replace('459 PHP', '100 credits'), True) for phrase in CORPUS['STRICT']] + [
    ('lower than 100 credits', True), ('beneath 100 credits', True),
    ('not greater than 100 credits', False), ('does not exceed 100 credits', False),
    ('not at least 100 credits', True), ('100 credits maximum', False)]


@pytest.mark.parametrize('phrase,strict', OPERATORS)
@pytest.mark.parametrize('price', [99, 100])
@pytest.mark.parametrize('decoded', [False, True])
def test_complete_initial_money_relation(candidate, monkeypatch, phrase, strict, price, decoded):
    world = World(products=[product(price=price)])
    world.query = 'Buy one red widget '+phrase+'. Use at most four questions.'
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(budget_strict=decoded))
    assert bool(world.purchases) is (price < 100 or not strict)


@pytest.mark.parametrize('phrase,strict', OPERATORS)
@pytest.mark.parametrize('price', [79, 80])
@pytest.mark.parametrize('channel', ['revision', 'conditional_approval'])
def test_complete_live_money_relation_invalidates_old_consent(candidate, monkeypatch, phrase, strict, price, channel):
    phrase = phrase.replace('100 credits', '80 credits')
    text = ('My budget is '+phrase+'.') if channel == 'revision' else ('Yes, only if it is '+phrase+'.')
    world = World(products=[product(price=price)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No. Keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                changes = ([{'action': 'replace', 'target': 'budget', 'value': 80, 'unit': 'credits',
                             'quote': text.rstrip('.')} ] if channel == 'revision' else [])
                value = response(context, text, changes=changes)
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=36)
    assert bool(world.purchases) is (price < 80 or not strict)
    if world.purchases: assert world.reply_count >= 2


@pytest.mark.parametrize('phrase', ['not under 100 credits', 'at least 100 credits',
                                    'no less than 100 credits', 'more than 100 credits'])
def test_unrepresented_lower_or_negated_relation_stays_unresolved(candidate, monkeypatch, phrase):
    world = World(products=[product(price=100)])
    world.query = 'Buy one red widget '+phrase+'.'
    run(candidate, monkeypatch, world)
    assert not world.purchases


@pytest.mark.parametrize('malformed', ['false', 0, 1, None])
def test_budget_strictness_is_typed(candidate, monkeypatch, malformed):
    world = World()
    run(candidate, monkeypatch, world, lambda c: c['rules'].update(budget_strict=malformed))
    assert not world.purchases


@pytest.mark.parametrize('unit', ['credits', 'tokens'])
def test_revision_unit_is_literal_and_does_not_create_conversion(candidate, monkeypatch, unit):
    text = 'My budget is less than or equal to 40 '+unit+'.'
    world = World(products=[product(price=40)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No. Keep that condition.' if 'withdraw' in message.lower() or 'change' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, changes=[{'action':'replace','target':'budget','value':40,'unit':unit,'quote':text.rstrip('.')}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is (unit == 'credits')


@pytest.mark.parametrize('channel', ['replacement', 'conditional'])
@pytest.mark.parametrize('cropped', [False, True])
def test_same_amount_inclusive_replacement_differs_from_an_added_condition(candidate, monkeypatch, channel, cropped):
    world = World(products=[product(price=99)], approval=True)
    world.query = world.query.replace('within 100 credits', 'under 100 credits')
    text = 'Replace my budget with at most 100 credits.' if channel == 'replacement' else 'Yes. Only if it stays at most 100 credits.'
    def shopper(message):
        if world.reply_count == 0:
            world.products[0]['price'] = 100
            return text
        return 'No. Keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                edits = [] if channel == 'conditional' else [{'action':'replace','target':'budget','value':100,'unit':'credits','budget_strict':True,'quote':'100 credits' if cropped else text.rstrip('.')}]
                value = response(context, text, changes=edits)
            return value
    run(candidate, monkeypatch, world, proxy=Proxy, limit=36)
    assert bool(world.purchases) is (channel == 'replacement')
    if world.purchases: assert world.reply_count >= 2


@pytest.mark.parametrize('malformed', ['false', 0, None])
def test_budget_revision_boolean_is_typed(candidate, monkeypatch, malformed):
    text = 'Replace my budget with at most 100 credits.'
    world = World(approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No.' if 'withdraw' in message.lower() or 'change' in message.lower() or 'replace' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, changes=[{'action':'replace','target':'budget','value':100,'unit':'credits','budget_strict':malformed,'quote':text.rstrip('.')}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize('comparison', ['not below', 'no less than', 'more than'])
@pytest.mark.parametrize('cropped', [False, True])
def test_lower_revision_cannot_become_a_ceiling_when_quote_is_cropped(candidate, monkeypatch, comparison, cropped):
    text = 'Set my budget '+comparison+' 50 credits.'
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No.' if 'withdraw' in message.lower() or 'change' in message.lower() or 'replace' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, changes=[{'action':'replace','target':'budget','value':50,'unit':'credits','budget_strict':False,'quote':'50 credits' if cropped else text.rstrip('.')}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize('operator', ['not exceeding', 'never exceeding', 'do not exceed'])
def test_comparator_negation_is_not_a_denied_budget_change(candidate, monkeypatch, operator):
    text = 'Set my budget '+operator+' 40 credits.'
    world = World(products=[product(price=40)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, changes=[{'action':'replace','target':'budget','value':40,'unit':'credits','quote':'40 credits'}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert chosen(world)['id'] == 'a' and world.reply_count == 2


@pytest.mark.parametrize('changed_amount', [40, 50])
def test_revision_operand_is_bound_to_the_actual_source(candidate, monkeypatch, changed_amount):
    text = 'Set my budget at most 40 credits.'
    world = World(products=[product(price=45)], approval=True)
    world.shopper = lambda message: text if world.reply_count == 0 else 'No.' if 'withdraw' in message.lower() or 'change' in message.lower() or 'replace' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, changes=[{'action':'replace','target':'budget','value':changed_amount,'unit':'credits','quote':'40 credits'}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize('reply', CORPUS['NO_PREF'] + ['I have no preference for grade.', 'No charger is acceptable.'])
def test_property_indifference_owns_its_property_and_no_other_object(candidate, monkeypatch, reply):
    world = World(products=[product('a', price=30), product('b', price=40)], approval=True, constraints=[])
    for row, grade in zip(world.products, ['basic', 'premium']): row['attributes']['grade'] = grade
    world.query += ' Ask about grade.'
    def shopper(message):
        if 'observed property grade' in message or 'What grade' in message: return reply
        return 'No. Keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == reply:
                value = response(context, reply, no_preference=True, clauses=[{'quote':reply.rstrip('.'),'kind':'no_preference'}])
            return value
    run(candidate, monkeypatch, world, lambda c:c.update(clarifications=[{'item':'1','field':'grade','hint_quote':'grade'}]), Proxy)
    assert bool(world.purchases) is (reply != 'No charger is acceptable.')
    if world.purchases: assert chosen(world)['id'] == 'a'


@pytest.mark.parametrize('negative', [False, True])
@pytest.mark.parametrize('metadata', ['omitted', 'neutral'])
def test_atomic_fact_has_actual_polarity_and_exact_scope(candidate, monkeypatch, negative, metadata):
    text = 'Yes, scarlet is not red.' if negative else 'No, scarlet is red.'
    world = World(products=[product(color='scarlet')], approval=True)
    world.shopper = lambda message: text if 'counts as' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if 'listing' in context:
                for relation in value['relations']: relation['values'] = []
            if context.get('reply') == text:
                value = response(context, text, not negative, clauses=None if metadata=='omitted' else [{'quote':text.rstrip('.'),'kind':'neutral'}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is (not negative)


@pytest.mark.parametrize('withdraw_note', [False, True])
def test_exact_scalar_confirmation_cannot_release_an_independent_note(candidate, monkeypatch, withdraw_note):
    text = 'Not blue. Include a handwritten note.'
    world = World(products=[product('a'), product('b', color='blue')], approval=True)
    def shopper(message):
        if world.reply_count == 0: return text
        if 'withdraw' in message.lower(): return 'Yes.' if withdraw_note else 'No. Keep that condition.'
        return 'Yes.'
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                value = response(context, text, changes=[{'action':'replace','target':'color','value':'blue','unit':'','quote':'Not blue'}],
                                 clauses=[{'quote':'Include a handwritten note','kind':'neutral'}])
            return value
    run(candidate, monkeypatch, world, lambda c:c['rules'].update(questions_limit=6), Proxy, 36)
    assert bool(world.purchases) is withdraw_note
    if world.purchases: assert chosen(world)['id'] == 'b'
