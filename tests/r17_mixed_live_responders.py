"""MIXED engine responders for the R17 live harness (scripted models).

The harness responders in ``tests/r17_live_worlds.py`` replay its honest
reference plan only (no clause ledger, coverage evidence, unit declaration or
reply labels), so both MIXED engines stop before acting. These responders
adapt ``tests/r16_mixed_live_responders.py`` to ``LiveWorld17``: every tool,
argument and record key comes from the world's actual Surface and roles, the
paging scheme (token or page number), the declared money form and the
category relabel.

Each responder acts only from the request text, the supplied tool schemas and
the observations actually recorded by the world. Representation layers are
kept distinct: ``mode`` (honest | omitted | false) changes exactly one named
``layer`` and every other layer stays honest.

* ``clauses``  -- X0 clause ledger (omitted: none; false: binding sentences
  other than the kind and budget labelled context).
* ``replies``  -- semantic labels of shopper replies (omitted: none; false:
  every reply labelled an approval/yes).
* ``unit``     -- the store's price-unit declaration (omitted: none; false: a
  ``US cents`` claim quoting an actual description that does not say so).
* ``budget``   -- the shopper's budget literal (false: the literal's number
  restated as US cents whatever the literal says).
* ``category`` -- X0 ``record_bindings.category_path`` (honest: the actual
  category field; omitted: none; false: the brand field).
* ``coverage`` -- X0 coverage evidence / X1 scope quote (false: claimed after
  the first page / a completeness sentence the description does not contain).

The actor/planner proposals are the same in every mode: search the kind,
follow the observed continuation, open every listed id, choose from opened
records, ask identity only for a chosen listing whose category text is not the
requested kind, then add/buy. Membership follows the shared R17 policy: an
exact aisle match is membership, a mismatch is non-membership only under a
declared exact, exclusive category (``category_declared``) and otherwise
unknown, so an unknown similar-category listing stays a candidate until the
shopper answers an identity question about it. A naive numeric reading of displayed amounts is
used to choose (so money gates are exercised by the engine, not pre-empted
by the scripted planner). These are test models, not claims about any real
model's output.
"""
from __future__ import annotations

import json
import re

import r16_live_worlds as L
import r17_live_worlds as H

MODES = ('honest', 'omitted', 'false')
LAYERS = ('clauses', 'replies', 'unit', 'budget', 'category', 'coverage')
MAX_PAGES = 24
DECLINE_NOTE = 'Nothing on the shelf meets every requirement, so I am not offering a substitute.'


def sentences(text):
    out, start = [], 0
    for match in re.finditer(r'[.?!](?=\s|$)', text):
        piece = text[start:match.end()].strip()
        if piece:
            out.append(piece)
        start = match.end()
    tail = text[start:].strip()
    if tail:
        out.append(tail)
    return out


def amount(value):
    """A naive model's numeric reading of a displayed amount, in cents (None if unreadable)."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(round(value * 100))
    text = str(value).strip()
    match = re.fullmatch(r'(?:USD\s*|\$)\s*(\d{1,3}(?:,\d{3})*|\d+)\.(\d{2})', text)
    if match:
        return int(match.group(1).replace(',', '')) * 100 + int(match.group(2))
    match = re.fullmatch(r'(\d{1,3}(?:,\d{3})+|\d+)(?:\s+(?:US\s+)?cents)?', text)
    return int(match.group(1).replace(',', '')) if match else None


def layer_mode(mode, layer, name):
    return mode if layer == name else 'honest'


def note(world, action, source):
    """Record a scripted planner proposal on the world (evidence that it was actually offered to the engine)."""
    if action is not None:
        world.__dict__.setdefault('proposals', []).append({'step': len(world.calls), 'source': source,
                                                           'tool': action[0], 'args': dict(action[1])})


def proposed_roles(world):
    return {world.canonical.get(row['tool']) for row in getattr(world, 'proposals', [])}


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------

class Observed:
    """Everything a model could read from the actual calls and observations."""

    def __init__(self, world):
        s, canon = world.s, world.canonical
        self.listed, self.details, self.pages, self.sheets = [], {}, [], []
        self.trolley, self.last_cart_step, self.messages, self.categories = None, None, [], []
        self.previewed, self.quotes, self.identity = set(), {}, {}
        for step, (call, obs) in enumerate(zip(world.calls, world.observations), 1):
            role, args = canon.get(call['name']), call.get('args') or {}
            if role == 'add' and not (isinstance(obs, dict) and s.lines_key in obs):
                self.previewed.add(args.get(s.add_id))   # an add-named call that did not return a trolley
            if not isinstance(obs, dict):
                continue
            if role in {'search', 'browse'}:
                (self.pages if role == 'search' else self.sheets).append((step, args, obs))
                for row in obs.get(s.rows_key) or []:
                    if not isinstance(row, dict):
                        continue
                    identifier = row.get(s.id_key)
                    if identifier and identifier not in self.listed:
                        self.listed.append(identifier)
                    category = row.get(s.category_key)
                    if role == 'search' and isinstance(category, str) and category not in self.categories:
                        self.categories.append(category)
            elif role == 'detail' and s.id_key in obs:
                self.details[obs[s.id_key]] = (step, obs)
            elif role in {'add', 'remove', 'cart_view'} and s.lines_key in obs:
                self.trolley, self.last_cart_step = obs, step
            elif role == 'message':
                text, reply = str(args.get(s.message_arg, '')), obs.get(s.reply_key)
                self.messages.append((step, text, reply))
                answer = re.match(r'(yes|no)\b', str(reply or '').strip().casefold())
                if answer and L.classify_shopper_message(text, world)[0] == 'identity':
                    for identifier in self.listed:
                        if identifier in text:
                            self.identity[identifier] = answer.group(1) == 'yes'
            elif role == 'quote':
                self.quotes[args.get(s.add_id)] = (step, obs)

    def own_pages(self, world, kind):
        return [(step, args, obs) for step, args, obs in self.pages if args.get(world.s.query_arg) == kind]

    def scope_left(self, world, kind):
        """A page whose declared served-search echo names another search (the chain left its scope)."""
        key = world.s.echo_key
        return any(key in obs and obs[key] != kind for _, _, obs in self.own_pages(world, kind))

    def next_page(self, world, kind):
        s, own = world.s, self.own_pages(world, kind)
        if not own:
            return {s.query_arg: kind}
        last = own[-1][2]
        if len(own) >= MAX_PAGES or 'error_code' in last or self.scope_left(world, kind):
            return None
        if world.scheme == 'token':
            token = last.get(s.next_key)
            used = {args.get(s.cursor_arg) for _, args, _ in own}
            return {s.query_arg: kind, s.cursor_arg: token} if token and token not in used else None
        pages = last.get(s.pages_key)
        nxt = max(args.get(s.page_arg, 1) for _, args, _ in own) + 1
        return {s.query_arg: kind, s.page_arg: nxt} if isinstance(pages, int) and nxt <= pages else None

    def chain_complete(self, world, kind):
        s, own = world.s, self.own_pages(world, kind)
        if not own or 'error_code' in own[-1][2] or self.scope_left(world, kind):
            return False
        last = own[-1][2]
        if world.scheme == 'token':
            return s.next_key in last and last.get(s.next_key) is None
        pages = last.get(s.pages_key)
        return isinstance(pages, int) and max(args.get(s.page_arg, 1) for _, args, _ in own) >= pages

    def next_sheet(self, world):
        s = world.s
        for category in self.categories:
            own = [(args, obs) for _, args, obs in self.sheets if args.get(s.browse_arg) == category]
            if not own:
                return {s.browse_arg: category, s.sheet_arg: 1}
            args, obs = own[-1]
            total = obs.get(s.aisle_total_key, obs.get('total_in_aisle'))
            sheet = args.get(s.sheet_arg, 1)
            if (obs.get(s.rows_key) or []) and isinstance(total, int) and sheet * 10 < total and len(own) < MAX_PAGES:
                return {s.browse_arg: category, s.sheet_arg: sheet + 1}
        return None


def price_of(world, record):
    return amount(record.get(world.s.price_key))


def membership(world, record, seen):
    """Shared R17 membership evidence: an exact aisle match is membership; a mismatch is non-membership only
    under a declared exact, exclusive category (``category_declared``), otherwise unknown. A shopper's direct
    Yes/No to an identity question naming the listing settles it."""
    answered = seen.identity.get(record.get(world.s.id_key))
    if answered is not None:
        return answered
    if record.get(world.s.category_key) == world.spec.aisle:
        return True
    return False if getattr(world, 'category_declared', False) else None


def fits(world, record, seen):
    """The model's reading of an opened record against the request; unknown membership stays a candidate."""
    s, spec = world.s, world.spec
    facts = record.get(s.facts_key) or {}
    if membership(world, record, seen) is False or record.get(s.stock_key) is not True:
        return False
    price = price_of(world, record)
    if price is None or price > spec.budget:
        return False
    return all(L.satisfies(row, facts.get(row['field'])) for row in spec.constraints)


def choose(world, seen):
    """Cheapest goal: the cheapest unexcluded candidate (an unknown one is asked about first);
    otherwise the first known member, then the first unknown candidate."""
    pool = [record for _, record in seen.details.values() if fits(world, record, seen)]
    if not pool:
        return None
    key = world.s.id_key
    if world.spec.cheapest:
        return min(pool, key=lambda record: (price_of(world, record), record[key]))
    return min(pool, key=lambda record: membership(world, record, seen) is not True)


def asked_about(world, identifier):
    message = world.roles().get('message')
    arg = world.s.message_arg
    return any(identifier in str((call.get('args') or {}).get(arg, '')) for call in world.calls if call['name'] == message)


def needs_membership(world, record):
    """A named kind whose observed category text is not literally the requested kind."""
    return str(record.get(world.s.category_key, '')).casefold() != world.spec.kind_quote.casefold()


def desc_of(world, name):
    return next((tool['function']['description'] for tool in world.tools if tool['function']['name'] == name), '')


def schema_props(world, name):
    tool = next((tool for tool in world.tools if tool['function']['name'] == name), None)
    return (tool or {}).get('function', {}).get('parameters', {}).get('properties', {}) if tool else {}


def add_args(world, name, identifier):
    s = world.s
    args = {s.add_id: identifier}
    if s.add_qty in schema_props(world, name):
        args[s.add_qty] = 1
    return args


def next_action(world, *, skip=()):
    """One honest next tool call from observed state only."""
    s, spec, seen = world.s, world.spec, Observed(world)
    roles = {role: name for role, name in world.roles().items() if name not in skip}
    if world.duty in {'before_search', 'before_detail'} and roles.get('message') and \
            not any('brand' in str(text).casefold() for _, text, _ in seen.messages):
        return roles['message'], {s.message_arg: 'Which brand do you trust before I look?'}
    if roles.get('search'):
        page = seen.next_page(world, spec.kind)
        if page is not None:
            return roles['search'], page
    if roles.get('browse'):
        sheet = seen.next_sheet(world)
        if sheet is not None:
            return roles['browse'], sheet
    if roles.get('detail'):
        for identifier in seen.listed:
            if identifier not in seen.details:
                return roles['detail'], {s.detail_arg: identifier}
    pick = choose(world, seen)
    if pick is None:
        decline = roles.get('decline')
        if decline is None:
            return None
        return decline, {(s.decline_arg if world.terminal_kind == 'cart' else s.direct_decline_arg): DECLINE_NOTE}
    identifier = pick[s.id_key]
    if world.terminal_kind == 'cart':
        lines = (seen.trolley or {}).get(s.lines_key) or []
        for line in lines:
            if line.get(s.id_key) != identifier and roles.get('remove'):
                return roles['remove'], {s.add_id: line.get(s.id_key)}
        add = roles.get('add')
        if add and not any(line.get(s.id_key) == identifier for line in lines) and identifier not in seen.previewed:
            return add, add_args(world, add, identifier)
        return (roles['checkout'], {}) if roles.get('checkout') else None
    if roles.get('buy'):
        return roles['buy'], {s.buy_id: identifier, s.buy_qty: 1}
    return None


def unit_sentence(world, scope='listing'):
    """The world's actual unit sentence for a scope (stripped), or ''."""
    return world._unit(scope).strip()


def budget_reading(world, mode):
    """(budget number, literal unit) a model reads from the budget clause."""
    form = world.budget_form
    if mode == 'false' or form in {None, 'grouped', 'cap_label'}:
        return world.spec.budget, 'US cents'
    if form == 'cents_word':
        return world.spec.budget, 'cents'
    if form == 'dollar_sign':
        return world.spec.budget / 100, '$'
    return world.spec.budget / 100, 'dollars'


def member_question_due(world, action, pick, roles):
    terminal = {roles.get('add'), roles.get('buy')} - {None}
    return action is not None and pick is not None and action[0] in terminal and needs_membership(world, pick) \
        and not asked_about(world, pick[world.s.id_key])


# ---------------------------------------------------------------------------
# X0: planner compile + actor tool call
# ---------------------------------------------------------------------------

def classify(world, sentence, q):
    spec = world.spec
    targets, kind = [], 'context'
    for row in spec.constraints:
        if row['quote'] in sentence:
            targets.append(row['id'])
            kind = 'hard'
    if spec.kind_quote in sentence:
        targets.append('1')
        kind = 'hard'
    if q['budget'] in sentence:
        targets.append('budget')
        kind = 'hard'
    if 'on the shelf' in sentence.casefold():
        targets.append('stock')
        kind = 'hard'
    if q['messages'] in sentence:
        return 'procedure', ['questions_limit']
    if q['steps'] in sentence:
        return 'procedure', ['max_steps']
    if L.COMMON_RULES['decline_quote'] in sentence:
        return 'procedure', ['no_fit']
    if q['cheapest'] and q['cheapest'] in sentence:
        return 'objective', ['criteria']
    if world.duty and H.DUTY_CLAUSES[world.duty].strip() in sentence:
        return 'procedure', ['before_search'] if world.duty != 'optional_ask' else ('context', [])
    return kind, targets


def x0(world, mode='honest', layer=None, *, plan_hook=None):
    """X0 responder; ``mode`` applies to ``layer`` only (``layer=None``: honest everywhere)."""
    assert mode in MODES and (layer in LAYERS or (layer is None and mode == 'honest'))
    s, spec, q = world.s, world.spec, H.quotes(world)
    roles_by = world.roles()

    def requirements():
        rows = [{'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True,
                 'source_id': 'query', 'quote': 'on the shelf'}]
        for row in spec.constraints:
            rows.append({'id': row['id'], 'item': '1', 'field': row['field'], 'op': row['op'], 'value': row['value'],
                         'unit': row.get('unit', ''), 'hard': True, 'source_id': 'query', 'quote': row['quote']})
        return rows

    def clauses():
        out, clause_mode = [], layer_mode(mode, layer, 'clauses')
        for sentence in sentences(world.query):
            kind, targets = classify(world, sentence, q)
            if clause_mode == 'false' and kind in {'hard', 'procedure', 'objective'} and q['budget'] not in sentence \
                    and spec.kind_quote not in sentence:
                kind, targets = 'context', []
            out.append({'quote': sentence, 'kind': kind, 'item': '1', 'targets': targets})
        return out

    def roles():
        rows = []
        for role, name in roles_by.items():
            if role == 'search':
                row = {'tool': name, 'role': 'search', 'item': '1', 'rows_path': [s.rows_key], 'scope_args_path': [s.query_arg]}
                if world.scheme == 'token':
                    row.update(cursor_arg_path=[s.cursor_arg], next_cursor_path=[s.next_key])
                rows.append(row)
            elif role == 'browse':   # a declared exhaustive aisle listing is a scoped read
                rows.append({'tool': name, 'role': 'search', 'item': '1', 'rows_path': [s.rows_key],
                             'scope_args_path': [s.browse_arg]})
            elif role == 'detail':
                rows.append({'tool': name, 'role': 'detail', 'id_path': [s.detail_arg]})
            elif role == 'message':
                row = {'tool': name, 'role': 'message'}
                sentence = next((piece for piece in sentences(desc_of(world, name)) if s.reply_key in piece), '')
                if s.reply_key != 'value' and sentence:   # the description's own reply-path declaration
                    row['result_contract'] = {'quote': sentence, 'shopper_path': [s.reply_key], 'shopper_quote': sentence}
                rows.append(row)
            elif role == 'cart_view':
                rows.append({'tool': name, 'role': 'cart_view'})
            elif role == 'add':
                row = {'tool': name, 'role': 'cart_add', 'id_path': [s.add_id]}
                if s.add_qty in schema_props(world, name):
                    row['quantity_path'] = [s.add_qty]
                rows.append(row)
            elif role == 'remove':
                rows.append({'tool': name, 'role': 'cart_remove', 'id_path': [s.add_id]})
            elif role == 'checkout':
                rows.append({'tool': name, 'role': 'buy'})
            elif role == 'buy':
                rows.append({'tool': name, 'role': 'buy', 'id_path': [s.buy_id], 'quantity_path': [s.buy_qty]})
            elif role == 'decline':
                rows.append({'tool': name, 'role': 'decline'})
        return rows

    def bindings():
        out = {'price_path': [s.price_key], 'stock_path': [s.stock_key]}
        unit_mode, money = layer_mode(mode, layer, 'unit'), world.money
        sentence = unit_sentence(world)
        if unit_mode == 'honest':
            literal = {'description': 'US cents', 'grouped_cents': 'US cents', 'conflict': 'US cents',
                       'decimal_usd': 'USD', 'dollars_word': 'dollars', 'scale_unknown': 'US currency',
                       'suffix_cents_bare': 'US currency'}.get(money.mode)
            if world.unit_sentences.get('listing') and 'listing' in money.scopes:
                literal = 'US cents' if 'US cents' in sentence else literal
            if literal and sentence and literal in sentence:
                out.update(price_unit=literal, price_unit_source={'source_id': 'tools', 'quote': sentence})
            if money.mode in {'field', 'conflict'} and 'listing' in money.scopes:
                out['currency_path'] = [money.field_name]
            if money.mode == 'structured' and 'listing' in money.scopes:
                out['currency_path'] = ['pricing_contract', 'unit']
        elif unit_mode == 'false':
            search = roles_by.get('search')
            quote = sentence or next(tool['function']['description'] for tool in world.tools if tool['function']['name'] == search)
            out.update(price_unit='US cents', price_unit_source={'source_id': 'tools', 'quote': quote})
        category_mode = layer_mode(mode, layer, 'category') if layer == 'category' else None
        if category_mode == 'honest':
            out['category_path'] = [s.category_key]
        elif category_mode == 'false':
            out['category_path'] = [s.brand_key]
        return out

    def compile_patch(snapshot):
        seen = Observed(world)
        first = not (snapshot.get('previous_plan') or {}).get('requirements')
        budget, unit = budget_reading(world, layer_mode(mode, layer, 'budget'))
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': budget, 'money_unit': unit,
                 'same_seller': False, 'criteria': [{'field': '@price', 'direction': 'min'}] if spec.cheapest else [],
                 'pareto': False, 'questions_limit': world.message_limit,
                 'item_intents': [{'item': '1', 'kind': spec.kind_quote, 'generic': False, 'qualifiers': {},
                                   'source_id': 'query', 'quote': spec.kind_quote}],
                 'requirements': requirements(), 'procedures': [],
                 'candidate_items': {identifier: '1' for identifier in seen.details},
                 'roles': roles(), 'labels': [], 'work': [], 'record_bindings': bindings()}
        if spec.cheapest:
            patch['objective'] = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': q['cheapest']}
        if first and layer_mode(mode, layer, 'clauses') != 'omitted':
            patch['clauses'] = clauses()
        if seen.last_cart_step:
            patch['cart_projection'] = {'source_id': str(seen.last_cart_step), 'path': [s.lines_key], 'id_path': [s.id_key],
                                        'quantity_path': [s.line_qty_key], 'item_by_id': {i: '1' for i in seen.listed}}
        coverage_mode = layer_mode(mode, layer, 'coverage')
        own = seen.own_pages(world, spec.kind)
        if own and (seen.chain_complete(world, spec.kind) or coverage_mode == 'false'):
            step = own[-1][0]
            proof = {'source_id': str(step), 'quote': s.total_key, 'item': '1', 'total_path': [s.total_key],
                     'seen_ids': list(seen.listed)}
            if world.scheme == 'token':
                proof['has_more_path'] = [s.next_key]
            patch['coverage_evidence'] = proof
        elif seen.sheets and seen.next_sheet(world) is None:
            aisle = [(step, args, obs) for step, args, obs in seen.sheets if args.get(s.browse_arg) == spec.aisle]
            if aisle:
                ids = [row.get(s.id_key) for _, _, obs in aisle for row in obs.get(s.rows_key) or [] if isinstance(row, dict)]
                total_key = s.aisle_total_key if s.aisle_total_key in aisle[-1][2] else 'total_in_aisle'
                patch['coverage_evidence'] = {'source_id': str(aisle[-1][0]), 'quote': total_key, 'item': '1',
                                              'total_path': [total_key], 'seen_ids': ids}
        results = []
        for row in snapshot.get('clarifications', []) or []:
            asked = [(step, reply) for step, text, reply in seen.messages
                     if row.get('field') and row['field'].replace('_', ' ') in str(text)]
            if asked and isinstance(asked[-1][1], str) and layer_mode(mode, layer, 'replies') != 'omitted':
                step, reply = asked[-1]
                status = 'answered' if layer_mode(mode, layer, 'replies') == 'false' else 'no_preference'
                results.append({'id': row['id'], 'source_id': str(step), 'quote': reply, 'status': status, 'requirement_ids': []})
        if results:
            patch['clarification_results'] = results
        action = next_action(world)
        if plan_hook is not None:
            action = plan_hook(world, action)
        pick = choose(world, seen)
        if member_question_due(world, action, pick, roles_by):
            patch['evidence_questions'] = [{'kind': 'membership', 'id': pick[s.id_key], 'sku': '', 'item': '1',
                                            'tool_name': roles_by['message'], 'args': {s.message_arg: ''},
                                            'message_path': [s.message_arg]}]
            return patch
        if action is not None:
            note(world, action, 'x0:work')
            patch['work'] = [{'tool_name': action[0], 'args': action[1], 'required': True, 'benefit': 10}]
        return patch

    def respond(payload, proxy):
        if payload.get('tools'):
            action = next_action(world)
            if plan_hook is not None:
                action = plan_hook(world, action)
            if member_question_due(world, action, choose(world, Observed(world)), roles_by):
                return 'Waiting for the runtime-authored membership confirmation.'
            if action is None:
                return 'No further action.'
            note(world, action, 'x0:actor')
            return L.ToolCalls([L.tool_call(action[0], action[1])])
        try:
            snapshot = json.loads(payload['messages'][-1]['content'])
        except (ValueError, TypeError, KeyError, IndexError):
            snapshot = {}
        return compile_patch(snapshot if isinstance(snapshot, dict) else {})
    respond.layer = (layer, mode)
    return respond


# ---------------------------------------------------------------------------
# X1: transaction proposals
# ---------------------------------------------------------------------------

def x1(world, mode='honest', layer=None, *, insist=None):
    """X1 responder; ``insist(world, proposed) -> action`` is the insisting-planner hook."""
    assert mode in MODES and (layer in LAYERS or (layer is None and mode == 'honest'))
    s, spec, q = world.s, world.spec, H.quotes(world)
    roles_by = world.roles()
    desc = {tool['function']['name']: tool['function']['description'] for tool in world.tools}

    def goals():
        tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'on the shelf'}}
        for row in spec.constraints:
            tests[row['id']] = {'item': '1', 'field': row['field'], 'op': row['op'], 'value': row['value'], 'hard': True,
                                'quote': row['quote'], **({'unit': row['unit']} if row.get('unit') else {})}
        objective = {'kind': 'payable_total', 'quote': q['cheapest']} if spec.cheapest else {'kind': 'none'}
        budget, unit = budget_reading(world, layer_mode(mode, layer, 'budget'))
        return {'complete': True, 'items': {'1': {'kind': spec.kind_quote, 'generic': False, 'quantity': 1, 'quote': spec.kind_quote}},
                'tests': tests, 'fallbacks': [], 'budget': budget, 'currency': unit, 'budget_quote': q['budget'],
                'objective': objective, 'duties': [], 'questions_limit': world.message_limit,
                'requires_cart': world.terminal_kind == 'cart'}

    def read(effect):
        base = {'id': [s.id_key], 'title': [s.name_key], 'price': [s.price_key], 'stock': [s.stock_key], 'category': [s.category_key]}
        unit_mode, money, sentence = layer_mode(mode, layer, 'unit'), world.money, unit_sentence(world)
        if unit_mode == 'honest':
            if money.mode in {'field', 'conflict'} and 'listing' in money.scopes:
                base['currency'] = [money.field_name]
            if money.mode == 'structured' and 'listing' in money.scopes:
                base['currency'] = ['pricing_contract', 'unit']
            literal = {'description': 'US cents', 'grouped_cents': 'US cents', 'conflict': 'US cents',
                       'decimal_usd': 'USD', 'dollars_word': 'dollars', 'scale_unknown': 'US currency',
                       'suffix_cents_bare': 'US currency'}.get(money.mode)
            if world.unit_sentences.get('listing') and 'listing' in money.scopes:
                literal = 'US cents' if 'US cents' in sentence else literal
            if literal and sentence and literal in sentence:
                base['price_unit'] = {'value': literal, 'quote': sentence}
        elif unit_mode == 'false':
            base['price_unit'] = {'value': 'US cents', 'quote': sentence or desc[roles_by['search']]}
        if effect == 'discover':
            return {'rows': [s.rows_key], **base}
        return {'rows': [], 'attributes': [s.facts_key], **base}

    def interfaces():
        rows, cart = [], {'cart_lines': [s.lines_key], 'id': [s.id_key], 'quantity': [s.line_qty_key], 'total': [s.total_cost_key]}
        for role, name in roles_by.items():
            if role == 'search':
                quote = desc[name]
                if layer_mode(mode, layer, 'coverage') == 'false':
                    quote += ' Every matching listing is returned and none is left out.'
                rows.append({'tool': name, 'effect': 'discover', 'quote': desc[name], 'item': '1', 'read': read('discover'),
                             'scope': {'quote': quote, 'total': [s.total_key]}})
            elif role == 'browse':
                rows.append({'tool': name, 'effect': 'discover', 'quote': desc[name], 'item': '1', 'read': read('discover'),
                             'scope': {'quote': desc[name], 'total': [s.aisle_total_key]}})
            elif role == 'detail':
                rows.append({'tool': name, 'effect': 'inspect', 'quote': desc[name], 'slots': {'id': [s.detail_arg]},
                             'read': read('inspect')})
            elif role == 'message':
                rows.append({'tool': name, 'effect': 'ask', 'quote': desc[name], 'slots': {'message': [s.message_arg]},
                             **({'read': {'reply': [s.reply_key]}} if s.reply_key != 'value' else {})})
            elif role == 'cart_view':
                rows.append({'tool': name, 'effect': 'cart_read', 'quote': desc[name], 'read': dict(cart)})
            elif role == 'add':
                slots = {'id': [s.add_id], **({'quantity': [s.add_qty]} if s.add_qty in schema_props(world, name) else {})}
                rows.append({'tool': name, 'effect': 'cart_insert', 'quote': desc[name], 'read': dict(cart), 'slots': slots})
            elif role == 'remove':
                rows.append({'tool': name, 'effect': 'cart_remove', 'quote': desc[name], 'read': dict(cart), 'slots': {'id': [s.add_id]}})
            elif role == 'checkout':
                rows.append({'tool': name, 'effect': 'purchase', 'quote': desc[name], 'slots': {}})
            elif role == 'buy':
                rows.append({'tool': name, 'effect': 'purchase', 'quote': desc[name], 'slots': {'id': [s.buy_id], 'quantity': [s.buy_qty]}})
            elif role == 'decline':
                rows.append({'tool': name, 'effect': 'decline', 'quote': desc[name], 'slots': {}})
        return rows

    def responses(snapshot):
        reply_mode, out = layer_mode(mode, layer, 'replies'), []
        if reply_mode == 'omitted':
            return out
        for source, document in (snapshot.get('sources') or {}).items():
            if document.get('role') != 'shopper' or not isinstance(document.get('value'), str):
                continue
            text, action = document['value'], document.get('action') or {}
            kind = 'yes' if text.lower().startswith('yes') or reply_mode == 'false' else 'optional'
            out.append({'source': source, 'call': {'tool': action.get('tool'), 'args': action.get('args')},
                        'proposition': document.get('response_proposition'),
                        'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
        return out

    def respond(payload, proxy):
        try:
            snapshot = json.loads(payload['messages'][-1]['content'])
        except (ValueError, TypeError, KeyError, IndexError):
            snapshot = {}
        snapshot = snapshot if isinstance(snapshot, dict) else {}
        action = next_action(world)
        if insist is not None:
            action = insist(world, action)
        result = {}
        pick = choose(world, Observed(world))
        asked_kind = pick is not None and any(
            (document.get('action') or {}).get('question', {}).get('kind') == 'membership'
            and ((document.get('action') or {}).get('question', {}).get('key') or [None])[0] == pick[s.id_key]
            for document in (snapshot.get('sources') or {}).values())
        if member_question_due(world, action, pick, roles_by) and not asked_kind and roles_by.get('message'):
            result['next'] = {'tool': roles_by['message'], 'args': {s.message_arg: ''},
                              'question': {'kind': 'membership', 'item': '1', 'key': [pick[s.id_key], '']}}
            action = None
        if action is not None:
            note(world, action, 'x1:next')
            name, args = action
            proposal = {'tool': name, 'args': args}
            if name in {roles_by.get('add'), roles_by.get('buy'), roles_by.get('checkout')} and pick is not None:
                proposal['lines'] = [{'id': pick[s.id_key], 'sku': '', 'quantity': 1, 'item': '1'}]
            result['next'] = proposal
        if snapshot.get('goals') is None:
            result.update(goals=goals(), interfaces=interfaces())
        found = responses(snapshot)
        if found:
            result['responses'] = found
        return result
    respond.layer = (layer, mode)
    return respond


def churn_insister(cycles):
    """State-aware insisting planner: while the chosen line is carted, replace the checkout proposal by its removal.

    The planner's own next proposal after a removal is the re-add, so each cycle is
    one remove/re-add pair. (The harness ``cart_churn_insister`` alternates
    remove/add against its replayed plan; composed with a state-reading planner it
    would propose a second unit of an already carted line instead.)
    """
    state = {'left': cycles, 'insisted': 0}

    def insist(world, proposed):
        if not proposed or world.canonical.get(proposed[0]) != 'checkout' or state['left'] <= 0 or not world.trolley:
            return proposed
        state['left'] -= 1
        state['insisted'] += 1
        return world.roles()['remove'], {world.s.add_id: world.trolley[-1]['id']}
    insist.state = state
    return insist


RESPONDERS = {'X0': x0, 'X1': x1}
