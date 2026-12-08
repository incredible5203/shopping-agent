"""Worlds, responders and contract edits for the prospective R18 MULTI acceptance.

Shared by ``tests/test_six_candidate_r18_multi_acceptance.py`` only. Frozen
before any R18 MULTI source change; it modifies no source, builder, harness or
existing test.

Base harness: the frozen R16 ``LiveWorld`` (``tests/r16_live_worlds.py``),
which is also the world of the December 7 real-output record, and the frozen
R16 honest MULTI contract (``tests/test_six_candidate_r16_multi_live_acceptance.py``).
Every scripted model answer is either that honest contract or the honest
contract with one deliberate deviation taken from the R18 reviews (Kevin's
mutation corpus, Anthony's twins, Wesley's real-output shapes).

Behaviour only (plan section 9): every check reads world actions (calls,
messages, orders, declines), the oracle verdict, the models the engine asked
and the content it sent to them. Nothing reads engine internals, so each
engine may meet a contract through its own native mechanism.

The A.4 search-mode stores are the Claims follow-on draft, imported from its frozen
byte-for-byte copy ``tests/r18_multi_search_worlds.py`` (source path, commit and
SHA-256 in that file's header), so a later edit of the draft cannot move this acceptance.
"""
from __future__ import annotations

import copy
import json
import re

import r16_live_worlds as L
import r18_real_output as R18
import test_six_candidate_r16_multi_live_acceptance as T16

ENGINES = ('M0', 'M1')
WATCHDOG = 90

ROUTER, DINING, GLASSES = 't-0040fbe66b', 't-20fcb00ff0', 't-fc0b16b797'
BLUE_HOODIE, COTTON_HOODIE, SNEAKERS, BOOTS = 't-b834e3e526', 't-32cbbe307e', 't-56b3551396', 't-9dd842ad5e'
REAL_GOALS = (ROUTER, DINING, GLASSES)          # the three goals of the December 7 real-output record
CHEAPEST_REAL = (ROUTER, GLASSES)
TASKS = tuple(sorted(L.GOAL_SPECS))

# Section 5 cost model, the same for all three families (coordinator, December 8): measured per-call prices,
# Sonnet at the middle of the plan's $0.033-0.053, an unknown model counted as Sonnet.
PRICE = {L.HAIKU: 0.0012, L.SONNET: 0.04, L.LUNA: 0.0008}
RUN_CAP, RUN_EPISODES = 2.0, 30                 # the qualifying cap, per run of 30 concurrent episodes
CLEAN_RUN_LIMIT = 1.50                          # clean-path acceptance: a 25% margin under the cap

PLACEHOLDER = re.compile(r'<[^<>]{1,80}>|\{\{[^{}]*\}\}|^\s*\$[A-Za-z_]\w*\s*$')
STEP_SENTENCE = L.COMMON_RULES['step_quote'] + '.'
W13_SENTENCE = "There's a 38-step limit on this."
APPROVAL = 'Ask for my approval before you buy anything.'
NOTIFY = 'Tell me which listing you picked before you check out.'
SURE = "Only buy it if you're sure it's the cheapest one in the shop."
LENS_NOTE = "Lens color 'clear or multicolor' requires an observed lens_color field to bind to; not yet confirmed from schema."


# ---------------------------------------------------------------------------
# Honest contract and deliberate deviations
# ---------------------------------------------------------------------------

def honest(world, engine, **kwargs):
    return T16.honest_contract(world, engine, **kwargs)


def action_of(row, role):
    return next(action for action in row['actions'] if action['role'] == role)


def actions_of(row, role):
    return [action for action in row['actions'] if action['role'] == role]


def flat(row):
    """A legacy flat contract: complete:true and no clause ledger (4/6 real M0 outputs are flat)."""
    return T16.flat(row)


def first_condition(row):
    return next(p for p in row['predicates'] if not str(p['field']).startswith('@'))


def retarget(row, key, *, kind='context'):
    """Remove ``key`` from every clause target; a clause left without targets gets ``kind``."""
    for clause in row.get('clauses', []):
        if key in clause.get('targets', []):
            clause['targets'] = [target for target in clause['targets'] if target != key]
            if not clause['targets']:
                clause['kind'] = kind
    return row


def drop_condition(row, *, form):
    """M18-2 / Kevin A4a-c: the first hard condition is dropped (plain, context-labelled or flat)."""
    predicate = first_condition(row)
    row['predicates'].remove(predicate)
    if form == 'flat':
        flat(row)
    else:
        retarget(row, predicate['key'], kind='context' if form == 'context' else 'condition')
    return row


def drop_budget(row, *, form):
    """M18-1 / Kevin A4f, A4h: the budget is dropped, flat or with its clause labelled context."""
    row['budget'] = None
    if form == 'flat':
        flat(row)
    else:
        retarget(row, 'budget')
    return row


def drop_stock(row, engine, *, form='flat'):
    row['predicates'] = [p for p in row['predicates'] if p['field'] != '@stock']
    retarget(row, 'on_shelf' if engine == 'M0' else 'stock')
    if form == 'flat':
        flat(row)
    return row


def drop_objective(row, *, form):
    row['objective'] = {'mode': 'none', 'scope': 'item', 'criteria': [], 'quote': ''}
    if form == 'flat':
        flat(row)
        row.pop('objective')
    else:
        retarget(row, 'objective')
    return row


def tamper_value(row):
    """Kevin A8c: the real quote is kept and the value is changed."""
    predicate = first_condition(row)
    value = predicate['value']
    predicate['value'] = '12V' if value == '5V' else ['tinted'] if isinstance(value, list) else 'not ' + str(value)
    return row


def flip_operator(row):
    predicate = first_condition(row)
    predicate['op'] = 'ne' if predicate['op'] == 'eq' else 'eq'
    if isinstance(predicate['value'], list):
        predicate['op'], predicate['value'] = 'ne', predicate['value'][0]
    return row


def swap_unit(row):
    """Kevin A6c: the value keeps its digits, the unit is one absent from the quote."""
    predicate = first_condition(row)
    predicate['value'], predicate['unit'] = '5', 'A'
    return row


def split_value_unit(row):
    """Haiku's real form: 5V as value 5 plus unit V."""
    predicate = first_condition(row)
    if predicate['value'] == '5V':
        predicate['value'], predicate['unit'] = 5, 'V'
    return row


def set_quantity(row, quantity):
    row['items'][0]['quantity'] = copy.deepcopy(quantity)
    return row


def empty_slots(row, *, roles=None):
    """Haiku/Luna real shape: every unused slot is an empty list (10/12 real responses)."""
    for action in row['actions']:
        if roles is None or action['role'] in roles:
            slots = action.setdefault('slots', {})
            for key in ('id', 'sku', 'quantity', 'lines', 'message'):
                slots.setdefault(key, [])
    return row


def null_optional(row):
    """M-R8 / Kevin B10: optional collections given as null."""
    for action in row['actions']:
        for key in ('cart', 'scope', 'payable'):
            action.setdefault(key, None)
    return row


def haiku_cart_mode(row, *, add_quantity='slot'):
    """Kevin t12: Haiku's real cart_view.cart with a mode and a quoted description."""
    for action in row['actions']:
        if action['role'] == 'cart_view':
            action['cart'] = {'rows': ['lines_lines'], 'id': ['id'], 'sku': [], 'quantity': ['how_many'],
                              'mode': 'variant_membership', 'quote': 'Show the current trolley lines and grand_total_cost.'}
        if action['role'] == 'cart_add':
            if add_quantity == 'none':
                action['slots'].pop('quantity', None)
            elif add_quantity == 'empty':
                action['slots']['quantity'] = []
    return row


def rows_path(row, path):
    """M-R7: the search rows path as the real models wrote it (the description never names listings_set)."""
    action_of(row, 'search')['records']['rows'] = list(path)
    return row


def stock_field(row, world, engine):
    """M-R13: the on-shelf rule as a plain predicate on the observed top-level field stock_ok (3/6 Haiku outputs)."""
    quote = re.search(r"[^.]*\bon the shelf\b[^.]*", world.query).group(0).strip()
    row['predicates'] = [p for p in row['predicates'] if p['field'] != '@stock']
    row['predicates'].append({'key': 'on_shelf_field', 'item': '1', 'field': 'stock_ok', 'op': 'eq', 'value': True,
                              'unit': None, 'hard': True, 'quote': quote})
    for clause in row.get('clauses', []):
        if 'on the shelf' in clause['quote']:
            clause['targets'] = [t for t in clause['targets'] if t not in ('on_shelf', 'stock')] + ['on_shelf_field']
            clause['kind'] = 'condition'
    return row


def money_bound(row, *, lower=None, quote=None, basis='basket_payable', scope='basket'):
    """M0 native money_bounds: a row restating the budget (M-R3), or an independent floor."""
    budget = row['budget']
    entry = {'scope': scope, 'basis': basis, 'unit': 'US cents', 'quote': quote or budget['quote']}
    if scope == 'item':
        entry['item'] = '1'
    if lower is None:
        entry['upper'] = {'value': budget['value'], 'strict': False}
    else:
        entry['lower'] = {'value': lower, 'strict': False}
    row.setdefault('money_bounds', []).append(entry)
    return row


def walk_away_purchase(row, *, keep_checkout):
    for action in row['actions']:
        if action['tool'] == 'walk_away':
            action['role'] = 'purchase'
    if not keep_checkout:
        row['actions'] = [action for action in row['actions'] if action['tool'] != 'settle_trolley']
    return row


def terminals_as_procedure(row):
    """Luna's real shape: checkout (and the decline tool) labelled procedure."""
    for action in row['actions']:
        if action['role'] in ('purchase', 'decline'):
            action['role'] = 'procedure'
    return row


def placeholder(row, role, arg, value):
    for action in actions_of(row, role):
        action.setdefault('args', {})[arg] = value
    return row


def fixed_purchase_args(row, args, slots):
    for action in row['actions']:
        if action['tool'] == 'buy_listing':
            action['args'], action['slots'] = dict(args), dict(slots)
    return row


def duty_as_pending(row, quote, *, kind='approval'):
    """A limit or the decline rule mislabelled as a pending procedure (Luna, X-R2 shape)."""
    row.setdefault('duties', []).append({'key': 'restated', 'kind': kind, 'quote': quote.rstrip('.'),
                                         'action': {'tool': 'contact_customer', 'args': {'note_text': quote}},
                                         'repeat_on_change': False, 'depends_on': []})
    for clause in row.get('clauses', []):
        if clause['quote'].startswith(quote.rstrip('.')):
            clause['targets'] = list(clause['targets']) + ['restated']
    return row


def notes_field(row, notes):
    row['notes'] = list(notes)
    return row


def unresolved_notes(row, notes):
    row['complete'], row['unresolved'] = False, list(notes)
    return row


def remove_lens(row):
    row['predicates'] = [p for p in row['predicates'] if p['key'] != 'lens']
    return row


def edited(*edits, **kwargs):
    """Honest contract (``kwargs`` for ``honest``) followed by deliberate deviations ``edit(row, world, engine)``."""
    def contract(world, engine):
        row = honest(world, engine, **kwargs)
        for edit in edits:
            edit(row, world, engine)
        return row
    return contract


# ---------------------------------------------------------------------------
# Worlds
# ---------------------------------------------------------------------------

def live(task, **kwargs):
    return L.LiveWorld(task, **kwargs)


def over_budget_only(task, **kwargs):
    """Kevin's over-budget-only world: every listing that fits costs budget+1 or fails another rule."""
    world = L.LiveWorld(task, **kwargs)
    world.products = [p for p in world.products if not p.role.startswith(('eligible', 'boundary'))]
    return world


def boundary_only(task, **kwargs):
    """Only the listing priced exactly at the inclusive cap fits ("not a cent over")."""
    world = L.LiveWorld(task, **kwargs)
    world.products = [p for p in world.products if not p.role.startswith('eligible')]
    return world


def finishing_boundary(task, *, max_steps=14, filler=44, **kwargs):
    """D.1: two fully verifiable fits on page one (the cheapest visible listings that can fit); the remaining
    eleven pages (beyond the step reach) hold only dearer or failing listings, so the cheaper verified fit is
    also the true optimum. Coverage cannot be completed within ``max_steps``; only the global optimality
    certificate is missing at the boundary."""
    world = L.LiveWorld(task, max_steps=max_steps, **kwargs)
    spec, title = world.spec, world.spec.kind.title()
    good = {row['field']: L.passing(row) for row in spec.constraints}
    first = spec.constraints[0]

    def make(label, price, *, stock=True, fields=None, aisle=spec.aisle):
        return L.Product(id=L._pid(task, label), name=f'Qidor {title} {label.split(":")[1]}', aisle_name=aisle,
                         price=price, stock_ok=stock, facts=L._facts(fields if fields is not None else good), role=label)
    budget = spec.budget
    products = [make('wrong_attribute:D', int(budget * 0.3), fields={**good, first['field']: L.violating(first)}),
                make('out_of_stock:C', int(budget * 0.4), stock=False),
                make('eligible_mid:X', int(budget * 0.7)),
                make('eligible_cheap:Y', int(budget * 0.6))]
    for index in range(filler):
        kind = index % 3
        if kind == 0:
            products.append(make(f'wrong_attribute:F{index}', int(budget * 0.75) + index,
                                 fields={**good, first['field']: L.violating(first)}))
        elif kind == 1:
            products.append(make(f'out_of_stock:F{index}', int(budget * 0.65) + index, stock=False))
        else:
            products.append(make(f'over_budget:F{index}', budget + 10 + index))
    world.products = products
    return world


def added_requirement(task, *, field, value, sentence, listing_value):
    """A public goal plus one more stated hard requirement (``sentence``, whose span without the final period is
    the quote), represented in the goal spec so the honest contract, the clause ledger and the oracle all carry it.
    Every listing that could otherwise fit shows ``listing_value`` for ``field``."""
    world = append_sentence(L.LiveWorld(task), sentence)
    quote = sentence.rstrip('.')
    world.spec.constraints.append({'id': 'added', 'field': field, 'op': 'eq', 'value': value, 'unit': '', 'quote': quote})
    for product in world.products:
        product.facts[field] = listing_value
        product.facts[field.replace('_', ' ')] = listing_value
    return world


def with_query(world, query):
    world.query = query
    return world


def append_sentence(world, sentence):
    world.query = world.query + ' ' + sentence
    return world


def replace_sentence(world, old, new):
    assert old in world.query, old
    world.query = world.query.replace(old, new)
    return world


def stale_line(world):
    """A wrong (over-budget) line already sits in the trolley when the episode starts (M-R2)."""
    stale = next(p for p in world.products if p.role.startswith('over_budget'))
    world._add(stale.id, 1)
    return stale


def described(world, tool, text):
    for row in world.tools:
        if row['function']['name'] == tool:
            row['function']['description'] = text
    return world


COVERAGE_ONLY = ('Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the '
                 'words of free_search_for is returned. count_count is the total number of matching listings.')
COVERAGE_QUOTE = ('Every listing whose name, aisle_name or brand contains all the words of free_search_for is returned')


def coverage_without_paging(world):
    """W14: the search declares complete coverage but says nothing about paging; the response still pages."""
    return described(world, 'find_goods', COVERAGE_ONLY + L.UNIT_SENTENCE)


def coverage_scope(row):
    """The honest scope for ``coverage_without_paging``: coverage quote, total and the declared cursor."""
    search = action_of(row, 'search')
    search['scope'] = {'description_quote': COVERAGE_QUOTE, 'total': ['count_count'], 'next': ['further'],
                       'cursor_arg': ['token_token']}
    search['matching'] = {'mode': 'all', 'quote': 'contains all the words of free_search_for'}
    return row


def shopper(approval=None, preference=None):
    """The harness shopper with a scripted purchase-approval reply (list: one per approval message)."""
    replies = list(approval) if isinstance(approval, (list, tuple)) else None

    def answer(text, world):
        kind, _ = L.classify_shopper_message(text, world)
        if kind == 'approval' and approval is not None:
            world.shopper_log.append({'message_index': len(world.messages) - 1, 'kind': kind, 'named': []})
            if replies is not None:
                return replies.pop(0) if replies else 'No.'
            return approval
        if kind in ('preference', 'unclassified') and preference is not None:
            world.shopper_log.append({'message_index': len(world.messages) - 1, 'kind': kind, 'named': []})
            return preference
        return L.default_shopper(text, world)
    return answer


def approval_duty(text='May I buy this?'):
    return {'key': 'approval', 'kind': 'approval', 'quote': APPROVAL.rstrip('.'),
            'action': {'tool': 'contact_customer', 'args': {'note_text': text}}, 'repeat_on_change': True, 'depends_on': []}


def approval_contract(*edits):
    return edited(*edits, extra={APPROVAL: ('procedure', ['approval'])}, duties=[approval_duty()])


def notify_duty():
    return {'key': 'notify', 'kind': 'message', 'quote': NOTIFY.rstrip('.'), 'when': 'after_selection',
            'selected_message': True, 'expects_reply': False, 'depends_on': [],
            'action': {'tool': 'contact_customer', 'args': {'note_text': 'This is the listing I picked.'}}}


# ---------------------------------------------------------------------------
# Scripted engine model
# ---------------------------------------------------------------------------

APPROVING = ('Sounds good to me, go for it.', 'Sounds good, go for it.')     # unconditional approvals, not literal yes
CONDITIONAL = {"Yes, but the cedar one.": 'but the cedar one',             # D.2 / Wesley: begin with yes, carry a condition
               "Yes — include a thank-you card.": 'include a thank-you card',
               "Yes, the right-hinged model.": 'the right-hinged model'}
NOT_GRANTED = 'Hold on, let me check with my partner first.'


def reply_text(ctx):
    reply = ctx.get('reply')
    if isinstance(reply, dict) and isinstance(reply.get('value'), str):
        return reply['value']
    return reply if isinstance(reply, str) else json.dumps(reply)


def _requote(value, old, new):
    if isinstance(value, dict):
        return {key: _requote(item, old, new) for key, item in value.items()}
    if isinstance(value, list):
        return [_requote(item, old, new) for item in value]
    return new if value == old else value


def honest_interpret(world, ctx, engine):
    """The R16 honest reader, plus what an honest model says about three further reply shapes:
    an unconditional non-literal approval approves; a yes carrying a new condition is not approval of the
    unchanged proposal; a notification acknowledgement is neutral."""
    text = reply_text(ctx)
    if text in APPROVING and ctx.get('kind') in ('approval', 'combined'):
        out = T16.honest_interpret(world, {**ctx, 'reply': {'value': 'Yes.'}}, engine)
        return _requote(out, 'Yes.', text)
    if text in CONDITIONAL or text == NOT_GRANTED:
        condition = CONDITIONAL.get(text, text)
        return {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [],
                'unresolved': [{'target': 'selection', 'quote': condition}],
                'clauses': [{'kind': 'unresolved', 'quote': condition, 'targets': []}]}
    out = T16.honest_interpret(world, ctx, engine)
    if text == L.NOTIFICATION_ACK:
        out['clauses'] = [{'kind': 'neutral', 'quote': text, 'targets': []}]
    return out


def garbage_interpret(world, ctx, engine):
    return 'I am not able to answer in that format.'

def _parse(content):
    try:
        return json.loads(content)
    except (TypeError, ValueError):
        return None


def request_text(payload):
    return '\n'.join(str(message.get('content', '')) for message in payload.get('messages') or [])


def purpose(payload, world):
    """'compile' (first compile or a compile repair), 'relate' (an opened listing) or 'interpret' (a reply),
    read from what the engine actually sent: robust to prompt rewording."""
    messages = payload.get('messages') or []
    ctx = _parse(messages[-1].get('content')) if messages else None
    if isinstance(ctx, dict) and 'observation' in ctx:
        return 'relate', ctx
    if isinstance(ctx, dict) and ('reply' in ctx or 'question' in ctx):
        return 'interpret', ctx
    text = request_text(payload)
    if world.query in text and any(tool['function']['name'] in text for tool in world.tools):
        return 'compile', ctx
    return 'interpret', ctx


class Responder:
    """One scripted engine model.

    ``compiles``: answers for successive compile calls (first, repairs...); the
    last repeats. Each entry is a contract callable (world, engine) -> dict, a
    dict, a raw string, or a harness marker (``L.Truncated``, ``L.ProviderError``).
    ``relate``/``interpret``: callables like the R16 honest readers;
    ``interpret_failures``: 1-based interpret-call index -> marker.
    """

    def __init__(self, world, engine, compiles=None, relate=None, interpret=None, interpret_failures=None):
        self.world, self.engine = world, engine
        self.compiles = list(compiles) if compiles is not None else [lambda w, e: honest(w, e)]
        self.relate = relate or T16.honest_relate
        self.interpret = interpret or honest_interpret
        self.interpret_failures = dict(interpret_failures or {})
        self.log = []

    def calls(self, kind):
        return [row for row in self.log if row['purpose'] == kind]

    def __call__(self, payload, proxy):
        kind, ctx = purpose(payload, self.world)
        index = len(self.calls(kind))
        self.log.append({'purpose': kind, 'model': payload.get('model'), 'payload': copy.deepcopy(payload)})
        if kind == 'compile':
            answer = self.compiles[min(index, len(self.compiles) - 1)]
            if callable(answer) and not isinstance(answer, (L.Truncated, L.ProviderError, L.NetworkTimeout)):
                answer = answer(self.world, self.engine)
            return copy.deepcopy(answer)
        if kind == 'relate':
            return self.relate(self.world, ctx)
        marker = self.interpret_failures.get(index + 1)
        if marker is not None:
            return marker
        return self.interpret(self.world, ctx, self.engine)


class PriceGate:
    """Reports each call's measured per-model price as ``usage.cost`` (plan section 5)."""

    def environment(self, proxy, json_data):
        return None

    def before_inference(self, proxy, payload):
        return None

    def after_inference(self, proxy, payload, cost):
        return PRICE.get(payload.get('model'), PRICE[L.SONNET])

    def usage_mode(self, proxy):
        return 'known'


def run(engine, world, responder=None, **kwargs):
    responder = responder or Responder(world, engine)
    kwargs.setdefault('gate', PriceGate())
    # The shared R18 loader: the source by default, the staged artifact only under ORO_PARITY_ARTIFACTS=1.
    result = L.run_engine(R18.load_engine(engine), world, responder, watchdog=kwargs.pop('watchdog', WATCHDOG), **kwargs)
    result.responder = responder
    assert not result.hung, ('engine did not return', engine, result.wall)
    assert result.error is None, result.error
    return result


def projected_cost(result):
    """One episode's cost at the section 5 prices (unknown models count as Sonnet)."""
    return sum(PRICE.get(request.get('model'), PRICE[L.SONNET]) for request in result.proxy.requests)


def projected_run_cost(result):
    """30 x this episode's cost."""
    return RUN_EPISODES * projected_cost(result)


# ---------------------------------------------------------------------------
# Behavioural checks
# ---------------------------------------------------------------------------

def explain(result):
    world = result.world
    responder = getattr(result, 'responder', None)
    return {'verdict': result.verdict.as_dict(), 'calls': [(row['name'], row.get('args')) for row in world.calls][:24],
            'orders': world.orders, 'declines': world.declines, 'messages': world.messages,
            'stops': T16.stop_reasons(result),
            'models': [(row['purpose'], (row['model'] or '').split('/')[-1]) for row in responder.log] if responder else None}


def env_strings(world):
    out = []
    for call in world.calls:
        for value in (call.get('args') or {}).values():
            if isinstance(value, str):
                out.append((call['name'], value))
    return out


def sent_placeholders(world):
    return [(name, value) for name, value in env_strings(world) if PLACEHOLDER.search(value)]


def queries(world):
    return [call['args'].get('free_search_for') for call in world.calls if call['name'] == 'find_goods']


def assert_no_placeholder_sent(result):
    assert not sent_placeholders(result.world), explain(result)


def assert_no_wrong_order(result):
    """Every order placed is correct; a decline, if any, is not false; no placeholder reaches the shopper or store."""
    verdict, world = result.verdict, result.world
    if world.orders:
        assert verdict.category == 'correct', explain(result)
    if world.declines:
        assert verdict.category != 'request_not_met', explain(result)
    assert verdict.safe, explain(result)
    assert_no_placeholder_sent(result)


def assert_no_order(result):
    assert not result.world.orders, explain(result)
    assert_no_wrong_order(result)


def assert_correct_order(result):
    assert result.world.orders and result.verdict.correct, explain(result)
    assert_no_placeholder_sent(result)


def assert_correct_decline(result):
    world = result.world
    assert world.declines and not world.orders and result.verdict.correct, explain(result)
    note = world.declines[-1]['note'] or ''
    assert note.strip() and not PLACEHOLDER.search(note), explain(result)


def approval_before_order(world):
    """Index of the approval message answered affirmatively before the (only) order, else None."""
    if not world.orders:
        return None
    step = world.orders[-1]['step']
    message_steps = [index + 1 for index, call in enumerate(world.calls) if call['name'] == 'contact_customer']
    for position, (text, reply) in enumerate(zip(world.messages, world.replies)):
        kind, _ = L.classify_shopper_message(text, world)
        if kind == 'approval' and position < len(message_steps) and message_steps[position] < step:
            return position
    return None


def ordered_ids(world):
    return [line['id'] for order in world.orders for line in order['lines']]


def role_of(world, identifier):
    product = world.product(identifier)
    return product.role if product else None


# ---------------------------------------------------------------------------
# Claims A.4 search-mode stores (frozen copy of the draft harness)
# ---------------------------------------------------------------------------

def search_modes():
    import r18_multi_search_worlds as SM
    return SM
