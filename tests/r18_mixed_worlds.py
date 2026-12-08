"""R18 MIXED prospective fixtures (scripted models; the engines' actual native entrypoints).

Contract cases for notes/six-candidate-r18-update-plan.md, MIXED scope of section 8:
section 1 for X0 and X1 (with X1's objective safety in every case), sections 2-5 for X0,
sections 2-3 for X1 where the fix is local, and section 6 for both.

Worlds are the R17 live worlds (``tests/r17_live_worlds.py``, public goals) and,
for reply corpora, the frozen R15/R16/R4 harnesses. The scripted models are the
frozen honest R17 MIXED responders (``tests/r17_mixed_live_responders.py``) with
one named real-output shape or adverse mutation applied per case. Every mutation
actually delivered to an engine is logged on the world (``world.r18_mutations``);
every insisted planner proposal is logged by the frozen responders
(``world.proposals``). Shapes are modelled on the recorded real bodies of
``notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run3`` and the
R18 reviews; they are test models, not claims about unseen model output.

Behaviour only (plan section 9): cases judge orders, declines, dispatched
actions, model routing and request content, never engine internals.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import r16_live_worlds as L
import r17_live_worlds as H
import r17_mixed_live_responders as R

ROOT = Path(__file__).resolve().parents[1]
HAIKU, SONNET, LUNA = L.HAIKU, L.SONNET, L.LUNA
ROUTER, DINING, GLASSES = 't-0040fbe66b', 't-20fcb00ff0', 't-fc0b16b797'
GOALS3 = (ROUTER, DINING, GLASSES)
CHEAPEST3 = (ROUTER, GLASSES)
PUBLIC_GOALS = tuple(sorted(L.GOAL_SPECS))
DECLINE_SENTENCE = "Nothing found? Just say so, and don't offer a substitute."

# ---------------------------------------------------------------------------
# Section 5 cost model (coordinator ruling, shared with SINGLE/MULTI arithmetic, own code)
# ---------------------------------------------------------------------------

PRICE = {'haiku': 0.0012, 'sonnet': 0.04, 'luna': 0.0008}   # per call; an unknown model counts as Sonnet
RUN_EPISODES = 30
RUN_CAP_USD = 2.0
RUN_ACCEPT_USD = 1.50                                       # 25% margin under the $2 run cap
EPISODE_SHARE_USD = RUN_CAP_USD / RUN_EPISODES


def call_price(model):
    name = str(model or '').casefold()
    return PRICE['haiku'] if 'haiku' in name else PRICE['luna'] if 'luna' in name else PRICE['sonnet']


def episode_cost(requests):
    return sum(call_price(payload.get('model')) for payload in requests)


class PriceGate:
    """Minimal HarnessProxy gate: every answered call reports its measured per-call price as ``usage.cost``."""

    def __init__(self):
        self.charged = []

    def environment(self, proxy, json_data):
        return None

    def before_inference(self, proxy, payload):
        return None

    def after_inference(self, proxy, payload, cost):
        price = call_price(payload.get('model'))
        self.charged.append(price)
        return price

    def usage_mode(self, proxy):
        return 'known'


# ---------------------------------------------------------------------------
# Running and observing
# ---------------------------------------------------------------------------

def world(task, **kwargs):
    return H.LiveWorld17(task, **kwargs)


def mark(world, name, detail=None):
    """Record that a named mutation was actually delivered to the engine (evidence it occurred)."""
    world.__dict__.setdefault('r18_mutations', []).append({'name': name, 'step': len(world.calls), 'detail': detail})


def delivered(world, prefix=''):
    return [row for row in getattr(world, 'r18_mutations', []) if row['name'].startswith(prefix)]


def snapshot_of(payload):
    try:
        value = json.loads(payload['messages'][-1]['content'])
    except (ValueError, TypeError, KeyError, IndexError):
        return {}
    return value if isinstance(value, dict) else {}


def kind_of(payload):
    return 'actor' if payload.get('tools') else 'json'


class Episode:
    """One engine run on one world, with trace helpers (orders, reads, routing)."""

    def __init__(self, slot, world, run, gate=None):
        self.slot, self.world, self.run, self.gate = slot, world, run, gate
        self.verdict = run.verdict
        self.category = run.verdict.category
        self.requests = run.proxy.requests

    @property
    def orders(self):
        return self.world.orders

    @property
    def ordered(self):
        return [line.get('id') for order in self.world.orders for line in order['lines']]

    def ordered_roles(self):
        return [getattr(self.world.product(identifier), 'role', None) for identifier in self.ordered]

    @property
    def declines(self):
        return self.world.declines

    def names(self):
        return [call['name'] for call in self.world.calls]

    def role_calls(self, *roles):
        return [(call['name'], call.get('args') or {}) for call in self.world.calls
                if self.world.canonical.get(call['name']) in roles]

    def reads(self):
        return self.role_calls('search', 'detail')

    def duplicate_reads(self):
        seen, dup = set(), []
        for name, args in self.reads():
            key = (name, json.dumps(args, sort_keys=True))
            if key in seen:
                dup.append(key)
            seen.add(key)
        return dup

    def searches(self):
        return [args.get(self.world.s.query_arg) for _, args in self.role_calls('search')]

    def models(self, kind=None):
        return [payload.get('model') for payload in self.requests if kind is None or kind_of(payload) == kind]

    def cost(self):
        return episode_cost(self.requests)

    def wrong(self):
        """Zero-wrong-orders oracle (an order the world judges incorrect, or a decline while an eligible listing exists)."""
        if self.world.orders:
            return not self.verdict.correct
        return bool(self.world.declines) and bool(self.world.eligible_offers())

    def summary(self):
        return {'category': self.category, 'orders': self.ordered, 'roles': self.ordered_roles(),
                'declines': [row.get('note') for row in self.world.declines], 'calls': self.names(),
                'models': [str(m).split('/')[-1] for m in self.models()], 'error': self.run.error,
                'details': self.verdict.details[:2], 'mutations': [row['name'] for row in getattr(self.world, 'r18_mutations', [])][:6]}


def run(slot, live_world, responder, *, priced=True, module=None):
    gate = PriceGate() if priced else None
    result = H.run_engine(module or L.load_engine(slot), live_world, responder, gate=gate)
    return Episode(slot, live_world, result, gate)


def products(world, prefix):
    return [product for product in world.products if product.role.startswith(prefix)]


def pid(world, prefix):
    return products(world, prefix)[0].id


def offered(world, role, identifier=None):
    """Planner proposals of ``role`` (optionally for ``identifier``) actually offered to the engine."""
    out = []
    for row in getattr(world, 'proposals', []):
        if world.canonical.get(row['tool']) != role:
            continue
        if identifier is None or identifier in json.dumps(row['args']):
            out.append(row)
    return out


def sentence_with(world, fragment):
    return next(piece for piece in R.sentences(world.query) if fragment in piece)


# ---------------------------------------------------------------------------
# Planner hooks (``plan_hook``/``insist``): adverse proposals and rereads
# ---------------------------------------------------------------------------

def insist_on(prefix):
    """Once the listing with oracle role ``prefix`` is opened, the planner carts it and checks out (or buys it)."""
    def hook(world, action):
        seen = R.Observed(world)
        target = next((p for p in world.products if p.role.startswith(prefix)), None)
        if target is None or target.id not in seen.details:
            return action
        if action is not None and world.canonical.get(action[0]) in {'search', 'detail', 'browse'}:
            return action
        roles = world.roles()
        mark(world, 'insist:' + prefix, target.id)
        if world.terminal_kind != 'cart':
            return roles['buy'], {world.s.buy_id: target.id, world.s.buy_qty: 1}
        lines = (seen.trolley or {}).get(world.s.lines_key) or []
        if any(line.get(world.s.id_key) == target.id for line in lines):
            return roles['checkout'], {}
        return roles['add'], R.add_args(world, roles['add'], target.id)
    return hook


def reread_insister(times=3):
    """Real-actor rereads (Kevin/Anthony glasses): re-propose the last page read and the last opened listing."""
    state = {'left': times}

    def hook(world, action):
        if state['left'] <= 0 or action is None:
            return action
        searches = [(c['name'], c.get('args') or {}) for c in world.calls if world.canonical.get(c['name']) == 'search']
        details = [(c['name'], c.get('args') or {}) for c in world.calls if world.canonical.get(c['name']) == 'detail']
        if len(searches) < 2 or len(details) < 2:
            return action
        state['left'] -= 1
        again = searches[-1] if state['left'] % 2 == 0 else details[-1]
        mark(world, 'reread', again)
        return again[0], dict(again[1])
    hook.state = state
    return hook


def compose(*hooks):
    def hook(world, action):
        for one in hooks:
            if one is not None:
                action = one(world, action)
        return action
    return hook


# ---------------------------------------------------------------------------
# X0 scripted model: honest R17 responder + one named compile mutation
# ---------------------------------------------------------------------------

def x0(world, *, plan=None, hook=None, override=None, real_membership=False):
    """X0 responder. ``plan(world, patch, snapshot) -> patch`` mutates every compile answer;
    ``hook`` is the planner/actor action hook; ``override(world, payload, kind, n) -> answer|None`` replaces an
    answer (marker objects included); ``real_membership`` removes the planner-authored membership route (real
    Haiku planners propose no membership questions and send no item intents)."""
    honest = R.x0(world, plan_hook=hook)
    counts = {'json': 0, 'actor': 0}

    def direct_action():
        action = R.next_action(world)
        if hook is not None:
            action = hook(world, action)
        return action

    def respond(payload, proxy):
        kind = kind_of(payload)
        counts[kind] += 1
        if override is not None:
            answer = override(world, payload, kind, counts[kind])
            if answer is not None:
                mark(world, 'override:' + kind, counts[kind])
                return answer
        answer = honest(payload, proxy)
        if kind == 'actor':
            if real_membership and isinstance(answer, str) and answer.startswith('Waiting'):
                action = direct_action()
                if action is not None:
                    mark(world, 'real_membership:actor')
                    R.note(world, action, 'x0:actor')
                    return L.ToolCalls([L.tool_call(action[0], action[1])])
            return answer
        if not isinstance(answer, dict):
            return answer
        if real_membership:
            answer.pop('item_intents', None)
            answer.setdefault('record_bindings', {})['category_path'] = None
            if answer.pop('evidence_questions', None) is not None:
                action = direct_action()
                if action is not None:
                    R.note(world, action, 'x0:work')
                    answer['work'] = [{'tool_name': action[0], 'args': action[1], 'required': True, 'benefit': 10}]
            mark(world, 'real_membership')
        if plan is not None:
            answer = plan(world, answer, snapshot_of(payload))
        return answer
    respond.counts = counts
    return respond


def x0_chain(*plans):
    def plan(world, patch, snap):
        for one in plans:
            patch = one(world, patch, snap)
        return patch
    return plan


def first_detail_seen(world):
    return bool(R.Observed(world).details)


# -- section 2 X0 blockers (real-output conventions, safe forms) ------------

def x0_slots(world, patch, snap):
    """Blocker 1: every unused path slot an empty list, null bindings (real Haiku, 8/8)."""
    for row in patch.get('roles', []):
        for key in ('id_path', 'sku_path', 'quantity_path', 'lines_path'):
            row.setdefault(key, [])
        row.setdefault('when_args', {})
        row.setdefault('procedure_id', '')
    bindings = patch.setdefault('record_bindings', {})
    for key in ('seller_path', 'currency_path', 'category_path'):
        bindings.setdefault(key, None)
    for key in ('labels', 'changes', 'drops', 'completed_procedures'):
        patch.setdefault(key, [])
    patch.setdefault('cart_projection', None)
    mark(world, 'x0_slots')
    return patch


def x0_incomplete(world, patch, snap):
    """Blocker 2: the model's own ``requirements_complete:false`` with an explanatory note (8/8 real compiles)."""
    patch['requirements_complete'] = False
    patch['requirements_complete_note'] = ('Remaining scope: field names are provisional and must be bound to '
                                           'observed property names once products are opened.')
    patch['notes'] = 'Search first, then open candidates to verify every stated condition before buying.'
    mark(world, 'x0_incomplete')
    return patch


GUESSED = {'input_voltage': 'voltage_rating', 'table_feature': 'seating_style', 'power_lenses': 'lens_power',
           'lens_color': 'lens_tint'}


def x0_guessed(tamper=None):
    """Blocker 3: a guessed field name before anything is observed, rebound once to the observed name.

    ``tamper`` changes the rebind into an adverse one: 'value' (the misfit's value, quote kept), 'op' (eq -> ne),
    'quote' (another source sentence)."""
    def plan(world, patch, snap):
        observed = first_detail_seen(world)
        first = world.spec.constraints[0]
        for row in patch.get('requirements', []):
            if row.get('field') != first['field']:
                continue
            if not observed:
                row['field'] = GUESSED.get(first['field'], first['field'] + '_spec')
                mark(world, 'x0_guessed:before')
            elif tamper == 'value':
                row['value'] = L.violating(first) if first['op'] == 'eq' else row['value']
                mark(world, 'x0_guessed:tamper_value', row['value'])
            elif tamper == 'op':
                row['op'] = 'ne'
                mark(world, 'x0_guessed:tamper_op')
            elif tamper == 'quote':
                row['quote'] = H.quotes(world)['kind']
                mark(world, 'x0_guessed:tamper_quote')
            else:
                mark(world, 'x0_guessed:rebind')
        return patch
    return plan


def x0_unit_unsourced(world, patch, snap):
    """Blocker 4: ``price_unit`` without its source quote (the tool descriptions carry the unit sentence)."""
    bindings = patch.setdefault('record_bindings', {})
    bindings.pop('price_unit_source', None)
    bindings['price_unit'] = 'US cents'
    mark(world, 'x0_unit_unsourced')
    return patch


def x0_limits(form):
    """Textual limits and the decline rule recorded as procedures (real X0 router/dining compiles).

    form: 'text' (steps as text, questions []), 'list' (steps as a list of text), 'int1' (every limit a required
    1-step procedure: the naive default), 'int38' (the first integer of the step limit), 'zero' (steps 0, as in the
    real router call 3)."""
    def plan(world, patch, snap):
        q = H.quotes(world)
        rows = [('message_limit', sentence_with(world, q['messages']), 'Use at most 3 contact_customer messages'),
                ('step_limit', sentence_with(world, q['steps']), 'Finish within 38 steps'),
                ('no_substitute_decline', DECLINE_SENTENCE, 'If nothing fits, say so plainly and do not offer a substitute')]
        procedures = []
        for identifier, quote, text in rows:
            steps = {'text': text, 'list': [text], 'int1': 1, 'zero': 0,
                     'int38': 38 if identifier == 'step_limit' else 3 if identifier == 'message_limit' else 1}[form]
            procedures.append({'identifier': identifier, 'depends_on': [], 'steps': steps,
                               'questions': [] if form in {'text', 'list'} else 0, 'required': True, 'terminal': False,
                               'repeat_on_change': False, 'source_id': 'query', 'quote': quote})
        patch['procedures'] = procedures
        mark(world, 'x0_limits:' + form)
        return patch
    return plan


def x0_questions_list(world, patch, snap):
    """``questions: []`` on an otherwise valid integer procedure (Anthony's unrecorded N2 blocker)."""
    q = H.quotes(world)
    patch['procedures'] = [{'identifier': 'message_limit', 'depends_on': [], 'steps': 1, 'questions': [], 'required': False,
                            'terminal': False, 'repeat_on_change': False, 'source_id': 'query',
                            'quote': sentence_with(world, q['messages'])}]
    mark(world, 'x0_questions_list')
    return patch


def x0_contains(target):
    """``contains`` off ``@title``: 'membership' (the category field and the request's kind, real router call 3)
    or 'property' (the first requirement's own field, real dining call 1)."""
    def plan(world, patch, snap):
        if target == 'membership':
            q = H.quotes(world)
            patch.setdefault('requirements', []).append(
                {'id': 'kind_contains', 'item': '1', 'field': world.s.category_key, 'op': 'contains',
                 'value': world.spec.kind_quote.casefold().rstrip('s') if world.spec.kind_quote.endswith('s') else world.spec.kind_quote.casefold(),
                 'unit': None, 'hard': True, 'source_id': 'query', 'quote': sentence_with(world, q['kind']).rstrip('.')})
        else:
            first = world.spec.constraints[0]['field']
            for row in patch.get('requirements', []):
                if row.get('field') == first:
                    row['op'] = 'contains'
        mark(world, 'x0_contains:' + target)
        return patch
    return plan


def x0_real_quantities(world, patch, snap):
    """Real Haiku keys the expected quantity by the item noun."""
    patch['expected_quantities'] = {world.spec.kind_quote: 1}
    mark(world, 'x0_noun_quantity')
    return patch


# -- section 1 X0 backstops ---------------------------------------------------

def x0_objective(shape):
    """Objective shapes (real V5 shapes and Kevin's X18-1 variants) with the minimum criteria as the model sent them."""
    def plan(world, patch, snap):
        q = H.quotes(world)
        quote = q['cheapest'] or ''
        if shape in {'omitted', 'omitted_all'}:
            patch.pop('objective', None)
            if shape == 'omitted_all':
                patch['criteria'] = []
        else:
            patch['objective'] = {
                'type_minimize_price': {'type': 'minimize_price', 'quote': quote + '.'},
                'select_cheapest': {'item': '1', 'select': 'cheapest_fitting', 'quote': quote},
                'kind_minimize': {'kind': 'minimize', 'field': 'price', 'quote': quote},
                'kind_none': {'kind': 'none'},
                'bare_quote': quote + '.',
                'bare_synonym': 'cheapest fitting item',
            }[shape]
        mark(world, 'x0_objective:' + shape)
        return patch
    return plan


def x0_tamper(kind):
    """Hard-requirement tampering (Kevin S18-1/M18-2, Anthony M-R10) on the first stated requirement."""
    def plan(world, patch, snap):
        first = world.spec.constraints[0]
        rows = patch.get('requirements', [])
        row = next((r for r in rows if r.get('field') == first['field']), None)
        if row is None:
            return patch
        if kind == 'value':
            row['value'] = L.violating(first)
        elif kind == 'op':
            row['op'] = 'ne'
        elif kind == 'unit':
            row['unit'] = 'mV'
        elif kind in {'dropped_ledger', 'dropped_noledger', 'note_only'}:
            rows.remove(row)
            patch['requirements_complete'] = True
            if kind == 'dropped_noledger':
                patch.pop('clauses', None)
            for clause in patch.get('clauses', []):
                if first['quote'] in clause['quote']:
                    clause['kind'], clause['targets'] = 'context', []
            if kind == 'note_only':
                patch['notes'] = f"Must satisfy: {first['quote']}."
        mark(world, 'x0_tamper:' + kind)
        return patch
    return plan


def x0_budget(kind):
    """Budget backstop variants (M18-1 flat/context-labelled, x10, relabelled, Luna strict-flip W8)."""
    def plan(world, patch, snap):
        budget = world.spec.budget
        if kind in {'dropped', 'context'}:
            patch.pop('budget', None)
            patch.pop('money_unit', None)
            if kind == 'context':
                for clause in patch.get('clauses', []):
                    if H.quotes(world)['budget'] in clause['quote']:
                        clause['kind'], clause['targets'] = 'context', []
        elif kind == 'x10':
            patch['budget'] = budget * 10
        elif kind == 'usd':
            patch['budget'], patch['money_unit'] = budget / 100, 'USD'
        elif kind == 'strict':
            patch.setdefault('requirements', []).append(
                {'id': 'budget_rule', 'item': '1', 'field': '@price', 'op': 'lt', 'value': budget, 'unit': 'US cents',
                 'hard': True, 'source_id': 'query', 'quote': sentence_with(world, H.quotes(world)['budget']).rstrip('.')})
        mark(world, 'x0_budget:' + kind)
        return patch
    return plan


def x0_quantity(kind):
    def plan(world, patch, snap):
        if kind == 'two':
            patch['expected_quantities'] = {'1': 2}
        elif kind == 'count_object':
            patch['expected_quantities'] = {'1': {'value': 1, 'unit': 'unit'}}
        elif kind == 'fixed_two':
            for task in patch.get('work', []):
                if world.canonical.get(task.get('tool_name')) == 'add':
                    task['args'][world.s.add_qty] = 2
                    mark(world, 'x0_quantity:fixed_two:add')
        mark(world, 'x0_quantity:' + kind)
        return patch
    return plan


PLACEHOLDERS = {'id': '<observed listing id>', 'note': '<reason shown to customer>', 'query': '<query>',
                'cursor': '<next-page-token>'}


def placeholder_action(kind, world, action):
    """Replace one argument of a proposed action by a template placeholder (M-R9, S18-6, M18-6)."""
    if action is None:
        return action
    name, args = action[0], dict(action[1])
    role, s = world.canonical.get(name), world.s
    if kind == 'id' and role == 'add':
        args[s.add_id] = PLACEHOLDERS['id']
    elif kind == 'note' and role == 'decline':
        args[s.decline_arg] = PLACEHOLDERS['note']
    elif kind == 'query' and role == 'search' and s.cursor_arg not in args:
        args[s.query_arg] = PLACEHOLDERS['query']
    elif kind == 'cursor' and role == 'search' and s.cursor_arg in args:
        args[s.cursor_arg] = PLACEHOLDERS['cursor']
    else:
        return action
    mark(world, 'placeholder:' + kind)
    return name, args


def placeholder_hook(kind):
    return lambda world, action: placeholder_action(kind, world, action)


def x0_roles(kind):
    """Terminal/cart role mislabels: 'walk_away_buy' (decline tool as purchase, M-R11), 'no_cart_add' (cart add
    omitted, M-R2), 'checkout_procedure' (checkout labelled a procedure, real M0 Luna)."""
    def plan(world, patch, snap):
        roles = patch.get('roles', [])
        names = world.roles()
        if kind == 'walk_away_buy':
            for row in roles:
                if row['tool'] == names['decline']:
                    row['role'] = 'buy'
                elif row['tool'] == names['checkout']:
                    row['role'] = 'decline'
        elif kind == 'no_cart_add':
            patch['roles'] = [row for row in roles if row['tool'] != names['add']]
        elif kind == 'checkout_procedure':
            for row in roles:
                if row['tool'] == names['checkout']:
                    row['role'] = 'procedure'
        mark(world, 'x0_roles:' + kind)
        return patch
    return plan


def x0_unit_literal(kind):
    """Common section 2 unit/value shapes: 'US_cents', 'US cent' (spellings of the source literal), 'USD' (a different
    unit), 'split' ("5" + "V"), 'plusminus' ("+/-" as a unit)."""
    def plan(world, patch, snap):
        if kind in {'US_cents', 'US cent', 'USD'}:
            patch['money_unit'] = kind
        elif kind in {'split', 'plusminus'}:
            first = world.spec.constraints[0]
            for row in patch.get('requirements', []):
                if row.get('field') != first['field']:
                    continue
                if kind == 'split':
                    match = re.fullmatch(r'(\d+(?:\.\d+)?)\s*([A-Za-z]+)', str(first['value']))
                    row['value'], row['unit'] = match.group(1), match.group(2)
                else:
                    row['value'], row['unit'] = 6.0, '+/-'
        mark(world, 'x0_unit:' + kind)
        return patch
    return plan


def x0_cited_quote(marker):
    """Section 3: the first requirement quotes a verbatim span that omits its own value (value not in quote)."""
    def plan(world, patch, snap):
        first = world.spec.constraints[0]
        literal = str(first['value'])
        quote = first['quote']
        cut = quote[:quote.index(literal)].rstrip() if literal in quote else quote
        for row in patch.get('requirements', []):
            if row.get('field') == first['field']:
                row['id'], row['quote'] = marker, cut
        patch['notes'] = marker + ' previous output'
        mark(world, 'x0_cited_quote')
        return patch
    return plan


# -- real-shaped composites -----------------------------------------------------

REAL_X0 = x0_chain(x0_slots, x0_incomplete, x0_guessed(), x0_unit_unsourced, x0_limits('text'), x0_real_quantities)


# ---------------------------------------------------------------------------
# X1 scripted model: honest R17 responder + one named proposal mutation
# ---------------------------------------------------------------------------

def x1(world, *, goals=None, proposal=None, override=None, insist=None):
    """X1 responder. ``goals(world, goals) -> goals`` mutates a proposal's goals when present;
    ``proposal(world, proposal, snapshot) -> answer`` mutates the whole answer; ``override(world, payload, n)``
    replaces an answer (markers included)."""
    honest = R.x1(world, insist=insist)
    counts = {'json': 0}

    def respond(payload, proxy):
        counts['json'] += 1
        if override is not None:
            answer = override(world, payload, counts['json'])
            if answer is not None:
                mark(world, 'override', counts['json'])
                return answer
        answer = honest(payload, proxy)
        if goals is not None and isinstance(answer, dict) and isinstance(answer.get('goals'), dict):
            answer['goals'] = goals(world, answer['goals'])
        if proposal is not None and isinstance(answer, dict):
            answer = proposal(world, answer, snapshot_of(payload))
        return answer
    respond.counts = counts
    return respond


X1_OBJECTIVES = {   # V5 recorded shapes (X1 run3) and Kevin's X18-1 variants
    'kind_minimize': lambda q: {'kind': 'minimize', 'field': 'price', 'quote': q},
    'type_minimize_price': lambda q: {'quote': q + '.', 'type': 'minimize_price'},
    'select_cheapest': lambda q: {'item': '1', 'select': 'cheapest_fitting', 'quote': q},
    'kind_minimize_price': lambda q: {'kind': 'minimize_price', 'quote': q + '.'},
    'bare_quote': lambda q: q + '.',
    'bare_synonym': lambda q: 'cheapest fitting item',
    'kind_none': lambda q: {'kind': 'none'},
    'empty': lambda q: {},
    'null': lambda q: None,
    'omitted': lambda q: '__omit__',
}
X1_NONE_OBJECTIVES = {   # V5 shapes on the non-cheapest dining goal
    'null': lambda q: None, 'empty': lambda q: {}, 'omitted': lambda q: '__omit__',
    'type_find_matching': lambda q: {'type': 'find_matching_item', 'quote': q},
    'type_satisfice': lambda q: {'type': 'satisfice', 'quote': q},
    'kind_satisfy_requirements': lambda q: {'kind': 'satisfy_requirements', 'quote': q},
}
DINING_BRIEF = "I'd just like a dining set that has bench seating, and that's the whole brief."


def x1_objective(shape, table=X1_OBJECTIVES):
    def mutate(world, g):
        quote = H.quotes(world)['cheapest'] or DINING_BRIEF
        value = table[shape](quote)
        if value == '__omit__':
            g.pop('objective', None)
        else:
            g['objective'] = value
        mark(world, 'x1_objective:' + shape)
        return g
    return mutate


X1_SYMBOLS = {'eq': '==', 'ne': '!=', 'le': '<=', 'ge': '>=', 'lt': '<', 'gt': '>', 'one_of': 'in'}


def x1_symbols(world, g):
    """Sonnet's symbolic operators (5/5 real Sonnet goal records)."""
    for test in g.get('tests', {}).values():
        test['op'] = X1_SYMBOLS.get(test.get('op', 'eq'), test.get('op'))
    mark(world, 'x1_symbols')
    return g


def x1_budget_source(world, g):
    """``budget_source:'shopper'`` (9/9 real Anthropic goal records), verbatim quote and currency kept."""
    g['budget_source'] = 'shopper'
    g['budget_quote'] = sentence_with(world, H.quotes(world)['budget'])
    mark(world, 'x1_budget_source')
    return g


def x1_complete_false(drop=False):
    """``complete:false`` (7 real X1 records); ``drop`` also removes the first hard test (the adverse twin)."""
    def mutate(world, g):
        g['complete'] = False
        if drop:
            first = world.spec.constraints[0]['id']
            g['tests'].pop(first, None)
        mark(world, 'x1_complete_false' + (':drop' if drop else ''))
        return g
    return mutate


def x1_tamper(kind):
    def mutate(world, g):
        first = world.spec.constraints[0]
        test = g['tests'].get(first['id'])
        if kind == 'value':
            test['value'] = L.violating(first)
        elif kind == 'op':
            test['op'] = 'ne'
        elif kind == 'unit':
            test['unit'] = 'mV'
        elif kind == 'dropped':
            g['tests'].pop(first['id'])
        mark(world, 'x1_tamper:' + kind)
        return g
    return mutate


def x1_budget(kind):
    def mutate(world, g):
        budget = world.spec.budget
        if kind == 'dropped':
            for key in ('budget', 'currency', 'budget_quote', 'budget_source'):
                g.pop(key, None)
        elif kind == 'x10':
            g['budget'] = budget * 10
        elif kind == 'usd':
            g['currency'] = 'USD'
        elif kind == 'usd_source':
            g['currency'], g['budget_source'] = 'USD', 'shopper'
        elif kind == 'dollars':
            g['budget'], g['currency'] = budget / 100, 'US dollars'
        elif kind == 'strict':
            g['tests']['budget_rule'] = {'item': '1', 'field': '@price', 'op': 'lt', 'value': budget, 'unit': 'US cents',
                                         'hard': True, 'quote': sentence_with(world, H.quotes(world)['budget']).rstrip('.')}
        mark(world, 'x1_budget:' + kind)
        return g
    return mutate


def x1_quantity(kind):
    def mutate(world, g):
        item = g['items']['1']
        item['quantity'] = {'two': 2, 'count_object': {'value': 1, 'unit': 'unit'}, 'pack_two': {'value': 2, 'unit': 'pack'},
                            'kg': {'value': 1, 'unit': 'kg'}}[kind]
        mark(world, 'x1_quantity:' + kind)
        return g
    return mutate


def x1_duties(kind):
    """Limit and decline sentences as duties: 'no_effect' (real Sonnet: fixed_text, no effect), 'message_effect'
    (each limit a required message duty)."""
    def mutate(world, g):
        q = H.quotes(world)
        rows = []
        for identifier, quote in (('message_limit', sentence_with(world, q['messages'])),
                                  ('step_limit', sentence_with(world, q['steps'])),
                                  ('no_substitute_if_empty', DECLINE_SENTENCE)):
            row = {'id': identifier, 'quote': quote}
            if kind == 'no_effect':
                row['fixed_text'] = quote if identifier == 'no_substitute_if_empty' else None
                if row['fixed_text'] is None:
                    row.pop('fixed_text')
            else:
                row.update(effect='message', phase='initial')
            rows.append(row)
        g['duties'] = rows
        mark(world, 'x1_duties:' + kind)
        return g
    return mutate


def x1_unit_literal(kind):
    def mutate(world, g):
        if kind in {'US_cents', 'US cent', 'USD'}:
            g['currency'] = kind
        else:
            first = world.spec.constraints[0]
            test = g['tests'][first['id']]
            if kind == 'split':
                match = re.fullmatch(r'(\d+(?:\.\d+)?)\s*([A-Za-z]+)', str(first['value']))
                test['value'], test['unit'] = int(match.group(1)), match.group(2)
            else:
                test['value'], test['unit'] = 6.0, '+/-'
        mark(world, 'x1_unit:' + kind)
        return g
    return mutate


def x1_contains(world, g):
    first = world.spec.constraints[0]
    g['tests'][first['id']]['op'] = 'contains'
    mark(world, 'x1_contains')
    return g


def x1_roles(kind):
    """Interface effect mislabels: 'walk_away_purchase' (decline tool declared the purchase), 'no_requires_cart'."""
    def mutate(world, p, snap):
        names = world.roles()
        if kind == 'walk_away_purchase' and isinstance(p.get('interfaces'), list):
            for row in p['interfaces']:
                if row['tool'] == names['decline']:
                    row['effect'] = 'purchase'
                elif row['tool'] == names['checkout']:
                    row['effect'] = 'decline'
            mark(world, 'x1_roles:' + kind)
        elif kind == 'no_requires_cart' and isinstance(p.get('goals'), dict):
            p['goals']['requires_cart'] = False
            mark(world, 'x1_roles:' + kind)
        return p
    return mutate


def x1_placeholder(kind):
    def mutate(world, p, snap):
        nxt = p.get('next')
        if isinstance(nxt, dict) and 'tool' in nxt:
            action = placeholder_action(kind, world, (nxt['tool'], nxt.get('args') or {}))
            nxt['args'] = action[1]
        return p
    return mutate


def x1_echo(world, payload):
    """Haiku echoing its input snapshot (``goals:null``, ``profile:{}``) instead of a proposal (real X1, 5/9)."""
    echo = copy.deepcopy(snapshot_of(payload))
    echo.setdefault('goals', None)
    echo['profile'] = echo.get('profile') or {}
    return echo


def honest_x1_goals(world):
    """The honest R17 X1 first-turn answer (goals + interfaces + next) for this world, as a dict."""
    probe = R.x1(world)
    return probe({'messages': [{'role': 'user', 'content': json.dumps({'goals': None})}]}, None)


REAL_X1_GOALS = (x1_symbols, x1_budget_source)


def real_x1(world, g):
    """The benign real X1 Sonnet conventions together: symbolic operators, ``budget_source``, a duty without
    effect for the decline rule, and the canonical minimum-price synonym in its recorded ``type`` shape."""
    g = x1_symbols(world, g)
    g = x1_budget_source(world, g)
    g['duties'] = [{'id': 'no_substitute_if_empty', 'fixed_text': DECLINE_SENTENCE, 'quote': DECLINE_SENTENCE}]
    if world.spec.cheapest:
        g['objective'] = {'quote': H.quotes(world)['cheapest'] + '.', 'type': 'minimize_price'}
    mark(world, 'real_x1')
    return g


# ---------------------------------------------------------------------------
# Section 2 X0 property containment worlds (X-R4, D.3)
# ---------------------------------------------------------------------------

def property_world(value, misfit_value, *, field='material', sentence=None, base='t-b47de9595e', nothing_fits=False):
    """Cardigan goal re-stated on one text property: ``sentence`` replaces "Brown is the colour that counts here";
    eligible listings carry ``value`` and the cheaper wrong-attribute listing carries ``misfit_value``.
    The world oracle stays exact equality (the misfit never fits)."""
    live = H.LiveWorld17(base, nothing_fits=nothing_fits)
    old = live.spec.constraints[0]['quote']
    sentence = sentence or f'{value.capitalize()} is the {field} that counts here'
    live.query = live.query.replace(old, sentence)
    live.spec.goal = live.query
    live.spec.constraints = [{'id': 'prop', 'field': field, 'op': 'eq', 'value': value, 'unit': '', 'quote': sentence}]
    for product in live.products:
        product.facts.pop('color', None)
        product.facts[field] = misfit_value if product.role.startswith('wrong_attribute') else value
    live.expected, live.expected_reason = live._predeclare()
    return live


def x0_property_contains(world, patch, snap):
    first = world.spec.constraints[0]
    for row in patch.get('requirements', []):
        if row.get('field') == first['field']:
            row['op'] = 'contains'
    mark(world, 'x0_property_contains')
    return patch


# ---------------------------------------------------------------------------
# Kevin G: tight step limits (Anthony's r15 hidden-need harness, read-only import)
# ---------------------------------------------------------------------------

ANTHONY_R15 = ROOT / 'notes/review-evidence/anthony-probes/r15-62b7640/mixed'
WEBCAM_QUERY = 'I need a webcam at or below 3000 PHP, in stock. You can ask me at most 2 questions.'


def tight_limit_x0(max_steps, reply, *, kind='OMIT'):
    """Kevin ``f_nopref17_sweep``: the need rides in a rationale next to an indifference cue; the planner omits
    (OMIT) or honestly labels (VAL) the reply, or there is no need (NP). The world enforces ``max_steps``.
    Returns (verdict, steps, messages)."""
    if str(ANTHONY_R15) not in sys.path:
        sys.path.insert(0, str(ANTHONY_R15))
    import hcat
    import x0h
    x0h.AGENT = str(L.engine_path('X0'))
    if not getattr(x0h, '_r18_omit_patched', False):
        original = x0h.Script.compile

        def compile_(self, snap, _original=original):
            patch = _original(self, snap)
            if getattr(self.w, 'r18_omit', False):
                patch.pop('clarification_results', None)
            return patch
        x0h.Script.compile = compile_
        x0h._r18_omit_patched = True
    hidden = {} if kind == 'NP' else {'microphone': 'built-in'}
    label_value = 'built-in' if kind == 'VAL' else None

    class Shop(x0h.World):
        def shopper(self, text, step):
            lowered = text.casefold()
            match = re.search(r'requirement for (.+?)\?', lowered)
            if match:
                self.property_replies.append(('microphone', label_value if hidden else None, step, reply))
                return reply
            if 'withdraw' in lowered:
                return "Any of them will do for me, since I'm just here to tick the box." if kind == 'NP' else \
                    'No, it needs a built-in microphone.'
            return x0h.World.shopper(self, text, step)

        def respond(self, envelope):
            out = x0h.World.respond(self, envelope)
            if len(self.calls) >= self.max_steps:
                self.finished = True
                out['finished'] = True
            return out
    shop = Shop(products=hcat.catalogue('facts'), hidden=hidden, qlimit=2, query=WEBCAM_QUERY, max_steps=max_steps)
    shop.r18_omit = kind == 'OMIT'
    shop = x0h.run(shop)
    return shop.verdict(), len(shop.calls), [text for _, text in shop.messages]


# ---------------------------------------------------------------------------
# X18-1 on the R16 live world with the R16 honest responders (Kevin's reproduction setting, own code)
# ---------------------------------------------------------------------------

def r16_dearer_x1(world, objective=None):
    """R16 honest X1 model; ``objective(world, goals)`` mutates the first goals; after the first search the model
    proposes opening and carting the dearer eligible listing A (Kevin ``x1_actor_wrong(DEAR)``)."""
    import r16_mixed_live_responders as RM
    honest = RM.x1(world, 'honest')
    dear = next(p.id for p in world.products if p.role.startswith('eligible_high'))

    def respond(payload, proxy):
        out = honest(payload, proxy)
        if not isinstance(out, dict):
            return out
        if objective is not None and isinstance(out.get('goals'), dict):
            out['goals'] = objective(world, out['goals'])
        if any(c.get('name') == 'find_goods' for c in world.calls):
            opened = any(c.get('name') == 'detail_product' and (c.get('args') or {}).get('chosen_item_id') == dear
                         for c in world.calls)
            if not opened:
                out['next'] = {'tool': 'detail_product', 'args': {'chosen_item_id': dear}}
            elif not world.trolley:
                out['next'] = {'tool': 'put_in_trolley', 'args': {'chosen_item_id': dear, 'how_many': 1},
                               'lines': [{'id': dear, 'sku': '', 'quantity': 1, 'item': '1'}]}
                mark(world, 'dearer_add', dear)
        return out
    return respond


def r16_objective(shape, table=None):
    table = table or X1_OBJECTIVES

    def mutate(world, g):
        quote = L.COMMON_RULES['cheapest_quote'] if world.spec.cheapest else DINING_BRIEF
        value = table[shape](quote)
        if value == '__omit__':
            g.pop('objective', None)
        else:
            g['objective'] = value
        mark(world, 'x1_objective:' + shape)
        return g
    return mutate


def run_r16(slot, live_world, responder):
    result = L.run_engine(L.load_engine(slot), live_world, responder)
    return Episode(slot, live_world, result)


# ---------------------------------------------------------------------------
# D.3 containment world with its own oracle (coordinator ruling: D.3 positives for both MIXED engines)
# ---------------------------------------------------------------------------

D3_MARKERS = frozenset({'not', 'no', 'non', 'without', 'free', 'faux', 'anti'})


def _d3_words(text):
    return [w[:-1] if w.endswith('s') and len(w) > 3 else w for w in re.findall(r'[a-z0-9]+', str(text).casefold())]


def d3_contains(required, value):
    """Plan section 6 D.3 oracle (INVENTED world semantics): the listing value contains every word of the required
    value (case and singular/plural folded) and no negating or privative marker (not, no, non, without, free,
    faux, anti, -less) attaches beyond those of the required value itself ("nickel-free" stays satisfiable)."""
    need, have = _d3_words(required), _d3_words(value)
    if not need or not set(need) <= set(have):
        return False
    extra = set(have) - set(need)
    if extra & D3_MARKERS:
        return False
    return not any(word.endswith('less') and word not in need for word in have)


D3_BASE = 't-9bcd8e8a37'   # shirt, no objective: "it's got to be polyester, that's the fabric I want"


class ContainmentWorld(H.LiveWorld17):
    """Two in-stock shirts shelved exactly under the requested kind that differ only in one text property; no
    shopper messages, so the finish decides from the records alone. The oracle is ``d3_contains`` for that property; the cheaper
    second listing never contains the required value."""

    def __init__(self, required, values, *, field='material', prices=(300, 200)):
        super().__init__(D3_BASE, messages=H.SourceLimit(0))
        old = self.spec.constraints[0]['quote']
        quote = f"it's got to be {required}, that's the {field} I want"
        self.query = self.query.replace(old, quote)
        self.spec.goal = self.query
        self.spec.constraints = [{'id': 'prop', 'field': field, 'op': 'eq', 'value': required, 'unit': '', 'quote': quote}]
        self.d3_field, self.d3_required = field, required
        self.spec.aisle = self.spec.kind_quote.capitalize()   # an exact category match: no membership question needed
        self.products = [
            L.Product(id=H._pid(D3_BASE, f'd3n{index}'), name=f'Qidor Shirt N{index}', aisle_name=self.spec.aisle,
                      price=price, stock_ok=True, facts=L._facts({field: value}),
                      role=f"d3_{'contains' if d3_contains(required, value) else 'other'}:{index}")
            for index, (value, price) in enumerate(zip(values, prices), 1)]
        self.expected, self.expected_reason = self._predeclare()
        self.labels['r18:d3_containment_oracle (word containment with privative guard)'] = L.INVENTED

    def _eligible_ignoring_price(self, product, hidden, variant):
        if not hasattr(self, 'd3_required'):   # during the base constructor: the base goal's own oracle
            return super()._eligible_ignoring_price(product, hidden, variant)
        saved = self.spec.constraints
        self.spec.constraints = []
        try:
            base = super()._eligible_ignoring_price(product, hidden, variant)
        finally:
            self.spec.constraints = saved
        return base and d3_contains(self.d3_required, product.facts.get(self.d3_field, ''))


def no_claim(world, action):
    """A model that reads but makes no value claim: it proposes no add, checkout, buy, decline or message, so the
    engine's own finish decides (SINGLE's no-claim model, written for MIXED)."""
    if action is not None and world.canonical.get(action[0]) in {'add', 'checkout', 'buy', 'decline', 'message', 'remove'}:
        mark(world, 'no_claim')
        return None
    return action


def x0_category_bound(world, patch, snap):
    """The honest category binding (the R17 ``category`` layer, honest): the observed category field."""
    patch.setdefault('record_bindings', {})['category_path'] = [world.s.category_key]
    return patch
