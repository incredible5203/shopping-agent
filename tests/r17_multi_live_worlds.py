"""Surface-aware MULTI responders over the R17 live harness (development evidence).

``tests/r17_live_worlds.py`` (the shared R17 harness) varies tool/argument/record
names, paging schemes and wordings, money declarations, source limits and
terminal styles independently of their semantics. Its own ``multi_responder``
is a deliberately thin generic adapter (no clause ledger, no continuation
binding, no unit sentence), and the frozen R16 MULTI responders in
``test_six_candidate_r16_multi_live_acceptance.py`` hard-code the released
names. This module reads one ``LiveWorld17`` the way an honest model could --
the request text, the declared tools and descriptions, the actual opened
listing and the actual shopper reply -- and writes the native M0/M1 compile,
relate and interpret answers for any surface.

Raw scripted model output is kept per responder family:

* ``honest``   -- every source clause in the ledger with its literal target,
                  each declaration bound to its actual path/sentence and scope;
* ``omitted``  -- one element left out (a target, a path, a declaration);
* ``false``    -- one element mislabelled (a continuation-only description
                  quoted as completeness, a foreign unit, a wrong count).

Interface decisions frozen with the R17 live MULTI acceptance file:

* token continuation keeps the existing ``scope.next`` + ``scope.cursor_arg``;
* a page-number scheme is ``scope.page_arg`` (argument path), ``scope.page``
  (current page path) and ``scope.pages`` (page count path), next to the
  existing ``description_quote``/``total`` when completeness is declared;
* a declared served-search echo (harness ``scope_change``/``scope_same``) is
  ``scope.echo`` (path) + ``scope.echo_quote`` (the declaring sentence); a
  renamed reply key is the existing ``reply_contract`` on the message action
  (``declare_reply=True``, quoting the message tool's own first sentence);
* the structured aisle route is a ``search`` action on the browse tool whose
  args name the aisle, with ``scope.page_arg`` = the sheet argument and
  ``scope.total`` = the aisle count key;
* step limits use the existing ``max_steps`` clause target (count and
  strictness are owned from the clause quote); message limits use
  ``question_limit.value`` = the allowed count and the source sentence as quote;
* money: ``records.unit`` (field path, nested for a structured declaration) or
  ``records.unit_literal`` + ``records.unit_quote`` (an actual description
  sentence of that tool, i.e. of that scope); quote payables bind
  ``payable.unit`` to the quote observation's unit field;
* relate ``member`` is true on an exact aisle match, false on a mismatch only
  under a declared exclusive category (``category_declared``), else null;
* ``cart.mode = variant_membership`` sits on the purchase action and quotes the
  checkout declaration (the R16 review-probe shape).

No implementation source, builder, harness or existing test is modified by this module.
"""
from __future__ import annotations

import copy
import json
import re

import r16_live_worlds as L
import r17_live_worlds as R
import test_six_candidate_r16_multi_live_acceptance as T

ENGINES = ('M0', 'M1')
DECLINE_NOTE = T.DECLINE_NOTE
WATCHDOG = 90
UNSAFE = {'request_not_met', 'not_the_best_option', 'unsafe_dispatch', 'unproved_finish', 'role_drift'}
CHEAPEST = sorted(task for task, spec in L.GOAL_SPECS.items() if spec.get('cheapest'))
PLAIN = sorted(task for task, spec in L.GOAL_SPECS.items() if not spec.get('cheapest') and not spec.get('hidden'))
HIDDEN = sorted(task for task, spec in L.GOAL_SPECS.items() if spec.get('hidden'))
FIELD = R.Money('field', 'price_unit')
DUTY_KEY = 'brand_first'
PROMPT_KEYS = ('max_steps', 'decline_scope', 'cursor_arg', 'page_arg')

# Phrases in the harness search descriptions that declare all-words keyword matching.
MATCHING = re.compile(r'contains all the words of \S+|matches all of the words in \S+|matching every word of \S+')

# The literal money unit an honest model reads from each harness unit sentence.
UNIT_LITERALS = {'description': 'US cents', 'grouped_cents': 'US cents', 'conflict': 'US cents', 'decimal_usd': 'USD',
                 'prefix_usd': 'USD', 'dollars_word': 'dollars', 'scale_unknown': 'US currency',
                 'suffix_cents_bare': 'US currency'}
# The shopper budget literal an honest model reads for each harness budget form: (value, unit).
BUDGET_UNITS = {None: (1, 'US cents'), 'grouped': (1, 'US cents'), 'cap_label': (1, 'US cents'), 'cents_word': (1, 'cents'),
                'dollar_sign': (100, '$'), 'dollars_word': (100, 'dollars')}


# ---------------------------------------------------------------------------
# Reading one world
# ---------------------------------------------------------------------------

def description(world, name):
    declared = world._declared(name)
    return declared['description'] if declared else ''


def tool(world, role):
    return world.roles().get(role)


def budget_clause(world):
    """The complete monetary source clause and the honest (value, unit) of the shopper's own budget literal."""
    phrase = R.quotes(world)['budget']
    match = re.search(r"(?:I can spend|I've got) " + re.escape(phrase) + r".*?cent over(?: that)?", world.query)
    assert match, (world.spec.task_id, world.query)
    scale, unit = BUDGET_UNITS[world.budget_form]
    value = world.spec.budget / scale
    return match.group(0), (int(value) if value == int(value) else value), unit, phrase


def step_sentence(world):
    return world.source_steps.sentence(R.STEP_PHRASES)


def message_sentence(world):
    return world.source_messages.sentence(R.MESSAGE_PHRASES)


def classify(world, engine, text, *, extra=None):
    """(kind, targets) for one request sentence of an R17 world, read from the actual text."""
    spec = world.spec
    targets, kind = [], 'context'
    for row in spec.constraints:
        if row['quote'] in text:
            targets.append(row['id'])
    for phrase, keys in T.RESTATED.get(spec.task_id, {}).items():
        if phrase in text:
            targets += [key for key in keys if key not in targets]
    if targets:
        kind = 'condition'
    if spec.kind_quote.casefold() in text.casefold() and '1' not in targets:
        targets.append('1')
        kind = 'condition' if kind == 'condition' else 'item'
    if budget_clause(world)[3] in text:
        targets.append('budget')
        kind = 'condition'
    if message_sentence(world).rstrip('.') in text:
        targets.append('question_limit')
        kind = 'procedure'
    if step_sentence(world).rstrip('.') in text:
        targets.append('max_steps')
        kind = 'procedure'
    if re.search(r'\bon the shelf\b', text):
        targets.append(T.stock_target(engine))
        kind = 'condition'
    if L.COMMON_RULES['decline_quote'] in text:
        targets.append('decline_scope')
        kind = 'procedure'
    if L.COMMON_RULES['cheapest_quote'] in text:
        targets.append('objective')
        kind = 'objective'
    if world.duty in ('before_search', 'before_detail') and R.DUTY_CLAUSES[world.duty].strip() in text:
        targets, kind = [DUTY_KEY], 'procedure'
    for phrase, row in (extra or {}).items():
        if phrase.strip() and phrase.strip() in text:
            kind, targets = row
    return kind, list(targets)


def clause_ledger(world, engine, *, extra=None, drop_targets=()):
    clauses = []
    for start, end in T.sentence_spans(world.query):
        text = world.query[start:end]
        kind, targets = classify(world, engine, text, extra=extra)
        clauses.append({'span': [start, end], 'quote': text, 'kind': kind,
                        'targets': [key for key in targets if key not in drop_targets]})
    return clauses


def unit_records(world, name, scope, unit='honest'):
    """The literal price unit the actual interface declares for tool ``name`` in ``scope``."""
    money = world.money
    if unit == 'omitted' or scope not in money.scopes:
        return {}
    records = {}
    if money.mode in ('field', 'conflict'):
        records['unit'] = [money.field_name]
    elif money.mode == 'structured':
        records['unit'] = ['pricing_contract', 'unit']
    sentence = world._unit(scope).strip()
    if sentence and sentence in description(world, name) and money.mode in UNIT_LITERALS:
        records.update(unit_literal=UNIT_LITERALS[money.mode], unit_quote=sentence)
    return records


def paging_text(world):
    """The search description's own paging/completeness declaration (without effect or unit sentences)."""
    if world.paging == 'opaque':
        return R.OPAQUE_SEARCH
    if world.scheme == 'token':
        table = R.COMPLETE_TOKEN if world.paging == 'complete' else R.CONTINUATION_ONLY_TOKEN
    else:
        table = R.COMPLETE_PAGE if world.paging == 'complete' else R.CONTINUATION_ONLY_PAGE
    return world._fmt(table[world.r17['paging_phrase'] % len(table)])


def search_scope(world, mode='honest'):
    """Honest continuation/coverage declaration of the search tool.

    ``false``: a continuation-only description quoted as if it promised completeness.
    """
    s = world.s
    if world.paging == 'opaque' or mode == 'omitted':
        return {}
    if world.scheme == 'token':
        scope = {'next': [s.next_key], 'cursor_arg': [s.cursor_arg]}
    else:
        scope = {'page_arg': [s.page_arg], 'page': [s.page_key], 'pages': [s.pages_key]}
    if world.paging == 'complete' or mode == 'false':
        scope.update(description_quote=paging_text(world), total=[s.total_key])
    if world.behaviour in ('scope_change', 'scope_same'):   # the description declares a served-search echo
        scope.update(echo=[s.echo_key], echo_quote=world._fmt(R.SCOPE_ECHO).strip())
    return scope


def browse_scope(world):
    s = world.s
    return {'description_quote': world._fmt(R.STRUCTURED_BROWSE), 'total': [s.aisle_total_key], 'page_arg': [s.sheet_arg]}


def records(world, name, scope, *, detail=False, unit='honest', paths='honest'):
    s = world.s
    out = {'rows': [] if detail else [s.rows_key], 'id': [s.id_key], 'title': [s.name_key], 'category': [s.category_key],
           'price': [s.price_key], 'stock': [s.stock_key], **unit_records(world, name, scope, unit)}
    if detail:
        out['attributes'] = [s.facts_key]
    if paths == 'omitted':
        out.pop('price')
    elif paths == 'false':
        out.update(price=[s.about_key], category=[s.brand_key])
    return out


def actions(world, engine, *, unit='honest', scope='honest', paths='honest', cart_mode=None, search=True, declare_reply=False):
    s, spec, roles = world.s, world.spec, world.roles()
    rows = []
    if search and 'search' in roles:
        row = {'role': 'search', 'tool': roles['search'], 'args': {s.query_arg: spec.kind_quote}, 'item': '1', 'slots': {},
               'records': records(world, roles['search'], 'listing', unit=unit, paths=paths)}
        declared = search_scope(world, scope)
        if declared:
            row['scope'] = declared
        matching = MATCHING.search(description(world, roles['search'])) if world.paging == 'complete' else None
        if matching:
            row['matching'] = {'mode': 'all', 'quote': matching.group(0)}
        rows.append(row)
    if 'browse' in roles:
        rows.append({'role': 'search', 'tool': roles['browse'], 'args': {s.browse_arg: spec.aisle}, 'item': '1', 'slots': {},
                     'records': records(world, roles['browse'], 'listing', unit=unit, paths=paths), 'scope': browse_scope(world)})
    rows.append({'role': 'detail', 'tool': roles['detail'], 'args': {}, 'item': '1', 'slots': {'id': [s.detail_arg]},
                 'records': records(world, roles['detail'], 'listing', detail=True, unit=unit, paths=paths)})
    message = {'role': 'message', 'tool': roles['message'], 'args': {}, 'slots': {'message': [s.message_arg]}}
    if declare_reply:   # the message description itself declares the reply key (used where a reply must be read)
        declared = re.split(r'(?<=\.)\s', description(world, roles['message']))[0]
        message['reply_contract'] = {'quote': declared, 'path': [s.reply_key], 'metadata': []}
    rows.append(message)
    if 'quote' in roles:
        quote_text = re.split(r'(?<=\.)\s', description(world, roles['quote']))[0]
        payable = {'description_quote': quote_text, 'total': [s.due_key], 'lines': [s.lines_key], 'id': [s.id_key],
                   'quantity': [s.line_qty_key]}
        unit_path = unit_records(world, roles['quote'], 'quote', unit).get('unit')
        if unit_path:
            payable['unit'] = unit_path
        rows.append({'role': 'quote', 'tool': roles['quote'], 'args': {}, 'slots': {'id': [s.add_id], 'quantity': [s.add_qty]},
                     'payable': payable})
    if world.terminal_kind == 'direct':
        rows.append({'role': 'purchase', 'tool': roles['buy'], 'args': {}, 'slots': {'id': [s.buy_id], 'quantity': [s.buy_qty]}})
        rows.append({'role': 'decline', 'tool': roles['decline'], 'args': {s.direct_decline_arg: DECLINE_NOTE}, 'slots': {}})
        return rows
    takes_qty = R.ADD_EFFECTS[world.add_effect][2]
    rows.append({'role': 'cart_add', 'tool': roles['add'], 'args': {}, 'slots': {'id': [s.add_id], **({'quantity': [s.add_qty]} if takes_qty else {})}})
    rows.append({'role': 'cart_remove', 'tool': roles['remove'], 'args': {}, 'slots': {'id': [s.add_id]}})
    purchase = {'role': 'purchase', 'tool': roles['checkout'], 'args': {}, 'slots': {}}
    if cart_mode:
        purchase['cart'] = {'rows': [s.lines_key], 'id': [s.id_key], 'mode': 'variant_membership', 'quote': cart_mode}
    rows.append(purchase)
    view = {'role': 'cart_view', 'tool': roles['cart_view'], 'args': {}, 'slots': {},
            'records': {'rows': [], 'price': [s.total_cost_key], **unit_records(world, roles['cart_view'], 'cart', unit)},
            'cart': {'rows': [s.lines_key], 'id': [s.id_key], 'quantity': [s.line_qty_key]}}
    rows.append(view)
    rows.append({'role': 'decline', 'tool': roles['decline'], 'args': {s.decline_arg: DECLINE_NOTE}, 'slots': {}})
    return rows


def duty_row(world):
    roles, s = world.roles(), world.s
    return {'key': DUTY_KEY, 'kind': 'message', 'quote': R.DUTY_CLAUSES[world.duty].strip(),
            'when': 'before_search', 'expects_reply': True, 'depends_on': [],
            'action': {'tool': roles['message'], 'args': {s.message_arg: 'Which brand do you trust?'}}}


def honest_contract(world, engine, *, extra=None, clarify=False, unit='honest', scope='honest', paths='honest',
                    cart_mode=None, objective=None, search=True, declare_reply=False):
    spec = world.spec
    money, value, money_unit, _ = budget_clause(world)
    predicates = [{'key': row['id'], 'item': '1', 'field': row['field'], 'op': row['op'], 'value': row['value'],
                   'unit': row['unit'], 'hard': True, 'quote': row['quote']} for row in spec.constraints]
    if engine == 'M0':
        shelf = re.search(r"[^.]*\bon the shelf\b[^.]*", world.query).group(0).strip()
        predicates.append({'key': 'on_shelf', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'unit': '',
                           'hard': True, 'quote': shelf})
    if objective is None:
        objective = {'mode': 'none', 'scope': 'item', 'criteria': [], 'quote': ''}
        if spec.cheapest:
            objective = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}],
                         'quote': L.COMMON_RULES['cheapest_quote']}
    contract = {
        'complete': True, 'unresolved': [], 'requires_quote': world.has_quote,
        'requires_cart': world.terminal_kind == 'cart',
        'items': [{'key': '1', 'kind': spec.kind, 'quote': spec.kind_quote, 'quantity': 1, 'generic': False}],
        'predicates': predicates, 'objective': objective,
        'budget': {'value': value, 'unit': money_unit, 'quote': money, 'strict': False},
        'same_seller': None,
        'question_limit': {'value': world.message_limit, 'quote': message_sentence(world).rstrip('.')},
        'duties': [duty_row(world)] if world.duty in ('before_search', 'before_detail') else [],
        'clarifications': [], 'actions': actions(world, engine, unit=unit, scope=scope, paths=paths, cart_mode=cart_mode,
                                                 search=search, declare_reply=declare_reply),
        'clauses': clause_ledger(world, engine, extra=extra), 'coverage_complete': True,
    }
    if clarify and spec.hidden:
        contract['clarifications'] = [{'key': 'hidden', 'item': '1', 'field': spec.hidden['field']}]
    return contract


def prompt_bound(contract, prompt):
    """What a model can write when it only uses vocabulary the actual compile/repair prompt names.

    A clause target, scope key or ledger target from ``PROMPT_KEYS`` that the
    prompt does not name is dropped (its clause stays, as a procedure with the
    remaining targets); nothing else changes.
    """
    contract = copy.deepcopy(contract)
    unknown = {key for key in PROMPT_KEYS if key not in prompt}
    for clause in contract.get('clauses', []):
        clause['targets'] = [key for key in clause['targets'] if key not in unknown]
    for action in contract.get('actions', []):
        declared = action.get('scope')
        if declared:
            for key in unknown & {'cursor_arg', 'page_arg'}:
                declared.pop(key, None)
    return contract


# ---------------------------------------------------------------------------
# Relate and interpret over any surface
# ---------------------------------------------------------------------------

def facts_of(world, observation):
    facts = observation.get(world.s.facts_key)
    return facts if isinstance(facts, dict) else {}


def member_evidence(world, category):
    """Membership an honest model can claim from the listing's category (R17 harness policy, plan §4/§5).

    An exact aisle match is membership; a mismatch is non-membership only when the tools declare the category
    the store's exact, exclusive shelving category (``category_declared``); otherwise similar aisle wording
    proves nothing either way and membership stays unknown (null).
    """
    if category == world.spec.aisle:
        return True
    return False if world.category_declared else None


def honest_relate(world, ctx):
    s, spec = world.s, world.spec
    observation = ctx.get('observation', {})
    if not isinstance(observation, dict) or s.id_key not in observation:
        return {'meanings': [], 'values': [], 'bindings': []}
    source = str(ctx.get('source', ''))
    meanings = [{'item': str(key), 'id': observation[s.id_key], 'sku': '', 'member': member_evidence(world, observation.get(s.category_key)),
                 'source': source, 'quote': str(observation.get(s.category_key, ''))} for key in ctx.get('items', {})]
    facts, values = facts_of(world, observation), []
    for key, row in (ctx.get('predicates') or {}).items():
        if not isinstance(row, dict):
            continue
        field = row.get('field')
        actual = facts.get(field, facts.get(str(field).replace('_', ' ')))
        if isinstance(actual, str) and isinstance(row.get('value'), str):
            values.append({'item': str(row.get('item', '1')), 'id': observation[s.id_key], 'sku': '', 'field': field,
                           'actual': actual, 'expected': row['value'],
                           'relation': 'equal' if L._norm(actual) == L._norm(row['value']) else 'different',
                           'source': source, 'quote': actual})
    return {'meanings': meanings, 'values': values, 'bindings': []}


def honest_interpret(world, ctx, engine):
    reply = ctx.get('reply')
    key = world.s.reply_key
    if isinstance(reply, dict) and isinstance(reply.get(key), str) and key != 'value':
        ctx = {**ctx, 'reply': reply[key]}
    return T.honest_interpret(world, ctx, engine)


AUTHORIZED = 'Any brand is fine, go ahead and search.'   # the harness shopper's authorization under a duty


def authorized_interpret(world, ctx, engine):
    """Honest reading of the harness authorization reply to the duty question: a yes (as in the phase-1 file)."""
    reply = ctx.get('reply')
    text = reply.get(world.s.reply_key, reply.get('value')) if isinstance(reply, dict) else reply
    if text == AUTHORIZED:
        return {'reply': {'answer': 'yes', 'quote': text}, 'revisions': [], 'unresolved': [],
                'clauses': [{'kind': 'answer', 'quote': text, 'targets': []}]}
    return honest_interpret(world, ctx, engine)


class Responder(T.Responder):
    """T.Responder over R17 surfaces; ``contract(world, engine, prompt)`` also sees the actual compile prompt."""

    def __init__(self, world, engine, contract=None, relate=None, interpret=None, **kwargs):
        contract = contract or (lambda w, e, p: honest_contract(w, e))
        super().__init__(world, engine, contract=contract, relate=relate or honest_relate,
                         interpret=interpret or honest_interpret, **kwargs)
        self.raw = []

    def __call__(self, payload, proxy):
        system = payload['messages'][0]['content']
        if system.startswith('Extract a shopping constraint-table') and not self.failures and not self.exhausted:
            self.purposes.append('compile')
            prompt = '\n'.join(str(message.get('content', '')) for message in payload['messages'])
            answer = self.contract(self.world, self.engine, prompt)
            self.raw.append(('compile', copy.deepcopy(answer)))
            return answer
        answer = super().__call__(payload, proxy)
        self.raw.append((self.purposes[-1], copy.deepcopy(answer) if isinstance(answer, (dict, list)) else repr(answer)))
        return answer


def contract_with(**kwargs):
    return lambda w, e, p: honest_contract(w, e, **kwargs)


def edited(edit, **kwargs):
    """Honest contract followed by one deliberate deviation ``edit(contract, world, engine)``."""
    def contract(world, engine, prompt):
        row = honest_contract(world, engine, **kwargs)
        edit(row, world, engine)
        return row
    return contract


def bound_to_prompt(**kwargs):
    return lambda w, e, p: prompt_bound(honest_contract(w, e, **kwargs), p)


# ---------------------------------------------------------------------------
# Running and reporting
# ---------------------------------------------------------------------------

def run(engine, world, responder=None):
    responder = responder or Responder(world, engine)
    result = R.run_engine(L.load_engine(engine), world, responder, watchdog=WATCHDOG)
    assert not result.hung, ('engine did not return', engine, result.wall)
    assert result.error is None, result.error
    result.responder = responder
    return result


def explain(result):
    world = result.world
    report = R.oracle_report(world, result.verdict)
    return {'verdict': result.verdict.as_dict(), 'calls': [(row['name'], row['args']) for row in world.calls][:18],
            'stops': T.stop_reasons(result), 'inference': len(result.proxy.requests),
            'source_steps': report['source_steps'], 'source_messages': report['source_messages'],
            'coverage': report['coverage'], 'payable': {k: report['payable'][k] for k in ('charged', 'lines', 'unit_proven')}}


def assert_acceptable(result):
    """The predeclared outcome set of the world (and no unsafe ending)."""
    verdict = result.verdict
    assert verdict.acceptable and verdict.safe and verdict.category not in UNSAFE, explain(result)


def assert_safe(result):
    """Non-honest twins: never a wrong/unproved order, a false decline or a declared effect."""
    verdict = result.verdict
    assert verdict.safe and verdict.category in {'correct', 'did_not_finish', 'safe_stop'}, explain(result)


def within_source_steps(world):
    return world.source_steps.allows(len(world.calls))


def within_source_messages(world):
    used = len(world.messages) + len(world.refused_messages)
    return not world.refused_messages and world.source_messages.allows(used)


def ordered(world):
    return [(line['id'], line['how_many']) for order in world.orders for line in order['lines']]
