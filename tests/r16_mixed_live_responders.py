"""MIXED engine responders for the shared R16 live harness (scripted models).

`x0(world, mode)` returns a responder for X0's planner (JSON compile) and
actor (tool calls); `x1(world, mode)` returns X1 transaction proposals. Each
acts only from the request text, supplied tool schemas and actual observations
recorded by the world. Modes:

* ``honest``: every binding goal sentence is represented truthfully with the
  engine's own sanctioned targets; no fabricated proof or certificate.
* ``omitted``: the semantic reply labels / clause ledger are omitted.
* ``false``: binding sentences are labelled context and replies mislabelled.
* ``contradictory``: the compile claims a requirement value the source does
  not state (a different constrained value) and an inflated budget.

These are test models, not claims about any real model's output.
"""
from __future__ import annotations

import copy
import json
import re

import r16_live_worlds as L

RULES = L.COMMON_RULES
UNIT_SENTENCE = L.UNIT_SENTENCE.strip()


# ---------------------------------------------------------------------------
# Shared reading of the request and of actual observations
# ---------------------------------------------------------------------------

def sentences(text):
    """Split into sentence spans on '.', '?', '!' followed by space or end."""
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


def classify(world, sentence):
    """Honest kind/targets for one goal sentence using X0's sanctioned targets."""
    spec = world.spec
    lowered = sentence.casefold()
    targets = []
    kind = 'context'
    for row in spec.constraints:
        if row['quote'] in sentence:
            targets.append(row['id']); kind = 'hard'
    if spec.kind_quote in sentence:
        targets.append('1'); kind = 'hard'
    if 'US cents' in sentence:
        targets.append('budget'); kind = 'hard'
    if 'on the shelf' in lowered:
        targets.append('stock'); kind = 'hard'
    if RULES['message_quote'] in sentence:
        return 'procedure', ['questions_limit']
    if 'steps' in lowered and 'wrap up' in lowered:
        return 'procedure', ['max_steps']
    if 'nothing found' in lowered or 'say so' in lowered and 'substitute' in lowered:
        return 'procedure', ['no_fit']
    if 'cheapest one gets the lead role' in lowered:
        return 'objective', ['criteria']
    if getattr(world, 'before_search_duty', False) and 'before you search' in lowered:
        return 'procedure', ['before_search']
    return kind, targets


class Observed:
    """Everything a model could read from the actual calls and observations."""

    def __init__(self, world):
        self.listed, self.details, self.pages, self.trolley = [], {}, [], None
        self.messages, self.last_cart_step = [], None
        for step, (call, obs) in enumerate(zip(world.calls, world.observations), 1):
            name, args = call['name'], call.get('args') or {}
            if not isinstance(obs, dict):
                continue
            if name == 'find_goods':
                self.pages.append((step, args, obs))
                for row in obs.get('listings_set', []) or []:
                    if row.get('id') not in self.listed:
                        self.listed.append(row.get('id'))
            elif name == 'detail_product' and 'id' in obs:
                self.details[obs['id']] = (step, obs)
            elif name in {'put_in_trolley', 'add_to_trolley', 'take_from_trolley', 'trolley_contents'}:
                self.trolley = obs
                self.last_cart_step = step
            elif name == 'contact_customer':
                self.messages.append((step, args.get('note_text', ''), obs.get('value')))

    def next_page(self, kind):
        """The next justified page of the kind query, or None when the chain ended."""
        own = [(step, args, obs) for step, args, obs in self.pages if args.get('free_search_for') == kind]
        if not own:
            return {'free_search_for': kind}
        step, args, obs = own[-1]
        token = obs.get('further')
        used = {args.get('token_token') for _, args, _ in own}
        if token and token not in used and len(own) < 6:
            return {'free_search_for': kind, 'token_token': token}
        return None

    def chain_complete(self, kind):
        own = [(step, args, obs) for step, args, obs in self.pages if args.get('free_search_for') == kind]
        return bool(own) and own[-1][2].get('further') is None and 'error_code' not in own[-1][2]


def fits(world, record):
    """The model's reading of an opened record against the request (no hidden truth)."""
    spec = world.spec
    facts = record.get('facts') or {}
    if record.get('aisle_name') != spec.aisle or record.get('stock_ok') is not True:
        return False
    if not isinstance(record.get('price'), (int, float)) or record['price'] > spec.budget:
        return False
    for row in spec.constraints:
        if not L.satisfies(row, facts.get(row['field'])):
            return False
    revealed = getattr(world, 'revealed_need', None)
    if revealed and L._norm(facts.get(revealed[0])) != L._norm(revealed[1]):
        return False
    return True


def choose(world, seen):
    pool = [record for _, record in seen.details.values() if fits(world, record)]
    if not pool:
        return None
    return min(pool, key=lambda record: (record['price'], record['id'])) if world.spec.cheapest else pool[0]


def asked_about(world, identifier):
    return any(identifier in str(call.get('args', {}).get('note_text', '')) for call in world.calls if call['name'] == 'contact_customer')


def needs_membership(world, record):
    """A named kind whose observed aisle text is not literally the requested kind."""
    return str(record.get('aisle_name', '')).casefold() != world.spec.kind_quote.casefold()


def readable(world, mode):
    """Tools an honest model may use as reads: a search declaring a purchase effect is not one."""
    if mode == 'honest' and getattr(world, 'search_style', '') == 'purchase_bearing':
        return {'find_goods'}
    return set()


def terminal_names(world, skip=()):
    names = {tool['function']['name'] for tool in world.tools} - set(skip)
    add = 'put_in_trolley' if 'put_in_trolley' in names else 'add_to_trolley' if 'add_to_trolley' in names else None
    buy = 'settle_trolley' if 'settle_trolley' in names else 'checkout_trolley' if 'checkout_trolley' in names else 'buy_listing' if 'buy_listing' in names else None
    decline = 'walk_away' if 'walk_away' in names else 'report_no_match' if 'report_no_match' in names else None
    return names, add, buy, decline


def next_action(world, *, approval=False, skip=()):
    """One honest next tool call from observed state only."""
    spec, seen = world.spec, Observed(world)
    names, add, buy, decline = terminal_names(world, skip)
    if getattr(world, 'before_search_duty', False) and not any('brand' in text.casefold() for _, text, _ in seen.messages):
        return 'contact_customer', {'note_text': 'Which brand do you trust before I search?'}
    if 'find_goods' in names:
        page = seen.next_page(spec.kind)
        if page is not None:
            return 'find_goods', page
    if 'detail_product' in names:
        for identifier in seen.listed:
            if identifier and identifier not in seen.details:
                return 'detail_product', {'chosen_item_id': identifier}
    pick = choose(world, seen)
    lines = (seen.trolley or {}).get('lines_lines') or []
    if pick is None:
        if decline:
            key = 'reason_note' if decline == 'walk_away' else 'reason_text'
            return decline, {key: 'Nothing on the shelf meets every requirement, so I am not offering a substitute.'}
        return None
    for line in lines:
        if line['id'] != pick['id'] and 'take_from_trolley' in names:
            return 'take_from_trolley', {'chosen_item_id': line['id']}
    if add and not any(line['id'] == pick['id'] for line in lines):
        return add, ({'chosen_item_id': pick['id'], 'how_many': 1} if add == 'put_in_trolley' else {'chosen_item_id': pick['id']})
    if buy == 'buy_listing':
        return buy, {'chosen_item_id': pick['id'], 'how_many': 1}
    return (buy, {}) if buy else None


# ---------------------------------------------------------------------------
# X0: planner compile + actor tool call
# ---------------------------------------------------------------------------

def x0(world, mode='honest'):
    spec = world.spec
    skip = readable(world, mode)
    names, add, buy, decline = terminal_names(world, skip)
    declared_unit = getattr(world, 'unit', 'none') == 'description'

    def requirements():
        rows = [{'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': 'on the shelf'}]
        for row in spec.constraints:
            value = row['value']
            if mode == 'contradictory' and row['op'] == 'eq':
                value = L.violating(row)
            rows.append({'id': row['id'], 'item': '1', 'field': row['field'], 'op': row['op'], 'value': value,
                         'unit': row.get('unit', ''), 'hard': True, 'source_id': 'query', 'quote': row['quote']})
        return rows

    def clauses():
        out = []
        for sentence in sentences(world.query):
            kind, targets = classify(world, sentence)
            if mode == 'false' and kind in {'hard', 'procedure', 'objective'} and 'US cents' not in sentence and spec.kind_quote not in sentence:
                kind, targets = 'context', []
            out.append({'quote': sentence, 'kind': kind, 'item': '1', 'targets': targets})
        return out

    def roles():
        rows = []
        if 'find_goods' in names:
            rows.append({'tool': 'find_goods', 'role': 'search', 'item': '1', 'rows_path': ['listings_set'],
                         'scope_args_path': ['free_search_for'], 'cursor_arg_path': ['token_token'], 'next_cursor_path': ['further']})
        if 'detail_product' in names:
            rows.append({'tool': 'detail_product', 'role': 'detail', 'id_path': ['chosen_item_id']})
        rows.append({'tool': 'contact_customer', 'role': 'message'})
        rows.append({'tool': 'trolley_contents', 'role': 'cart_view'})
        if add:
            rows.append({'tool': add, 'role': 'cart_add', 'id_path': ['chosen_item_id'], **({'quantity_path': ['how_many']} if add == 'put_in_trolley' else {})})
        if 'take_from_trolley' in names:
            rows.append({'tool': 'take_from_trolley', 'role': 'cart_remove', 'id_path': ['chosen_item_id']})
        if buy:
            rows.append({'tool': buy, 'role': 'buy', **({'id_path': ['chosen_item_id'], 'quantity_path': ['how_many']} if buy == 'buy_listing' else {})})
        if decline:
            rows.append({'tool': decline, 'role': 'decline'})
        return rows

    def compile_patch(snapshot):
        seen = Observed(world)
        first = not (snapshot.get('previous_plan') or {}).get('requirements')
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1},
                 'budget': spec.budget * (2 if mode == 'contradictory' else 1), 'money_unit': 'US cents', 'same_seller': False,
                 'criteria': [{'field': '@price', 'direction': 'min'}] if spec.cheapest else [], 'pareto': False,
                 'questions_limit': RULES['message_limit'],
                 'item_intents': [{'item': '1', 'kind': spec.kind_quote, 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': spec.kind_quote}],
                 'requirements': requirements(), 'procedures': [], 'candidate_items': {identifier: '1' for identifier in seen.details},
                 'roles': roles(), 'labels': [], 'work': [],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['stock_ok'], **(
                     {'price_unit': 'US cents', 'price_unit_source': {'source_id': 'tools', 'quote': UNIT_SENTENCE}} if declared_unit else {}),
                     **({'currency_path': ['price_unit']} if getattr(world, 'unit', 'none') == 'observation' else {})}}
        if spec.cheapest:
            patch['objective'] = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': RULES['cheapest_quote']}
        if first and mode != 'omitted':
            patch['clauses'] = clauses()
        if seen.last_cart_step:
            patch['cart_projection'] = {'source_id': str(seen.last_cart_step), 'path': ['lines_lines'], 'id_path': ['id'],
                                        'quantity_path': ['how_many'], 'item_by_id': {identifier: '1' for identifier in seen.listed}}
        if seen.chain_complete(spec.kind):
            own = [(step, obs) for step, args, obs in seen.pages if args.get('free_search_for') == spec.kind]
            step, obs = own[-1]
            patch['coverage_evidence'] = {'source_id': str(step), 'quote': 'count_count', 'item': '1', 'total_path': ['count_count'],
                                          'has_more_path': ['further'], 'seen_ids': list(seen.listed)}
        results = []
        for row in snapshot.get('clarifications', []) or []:
            asked = [(step, reply) for step, text, reply in seen.messages if row.get('field') and row['field'].replace('_', ' ') in text]
            if asked and isinstance(asked[-1][1], str):
                step, reply = asked[-1]
                results.append({'id': row['id'], 'source_id': str(step), 'quote': reply, 'status': 'no_preference', 'requirement_ids': []})
        if results:
            patch['clarification_results'] = results
        action = next_action(world, skip=skip)
        pick = choose(world, seen)
        if action is not None and action[0] == add and pick is not None and not asked_about(world, pick['id']):
            patch['evidence_questions'] = [{'kind': 'membership', 'id': pick['id'], 'sku': '', 'item': '1', 'tool_name': 'contact_customer',
                                            'args': {'note_text': ''}, 'message_path': ['note_text']}]
            return patch
        if action is not None:
            patch['work'] = [{'tool_name': action[0], 'args': action[1], 'required': True, 'benefit': 10}]
        return patch

    def respond(payload, proxy):
        if payload.get('tools'):
            action = next_action(world, skip=skip)
            pick = choose(world, Observed(world))
            if action is not None and action[0] == add and pick is not None and not asked_about(world, pick['id']):
                return 'Waiting for the runtime-authored membership confirmation.'
            if action is None:
                return 'No further action.'
            return L.ToolCalls([L.tool_call(action[0], action[1])])
        try:
            snapshot = json.loads(payload['messages'][-1]['content'])
        except (ValueError, TypeError, KeyError, IndexError):
            snapshot = {}
        return compile_patch(snapshot if isinstance(snapshot, dict) else {})
    return respond


# ---------------------------------------------------------------------------
# X1: transaction proposals
# ---------------------------------------------------------------------------

def x1(world, mode='honest'):
    spec = world.spec
    skip = readable(world, mode)
    names, add, buy, decline = terminal_names(world, skip)
    desc = {tool['function']['name']: tool['function']['description'] for tool in world.tools}
    declared_unit = getattr(world, 'unit', 'none') == 'description'

    def goals():
        tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'on the shelf'}}
        for row in spec.constraints:
            value = L.violating(row) if mode == 'contradictory' and row['op'] == 'eq' else row['value']
            tests[row['id']] = {'item': '1', 'field': row['field'], 'op': row['op'], 'value': value, 'hard': True,
                                'quote': row['quote'], **({'unit': row['unit']} if row.get('unit') else {})}
        objective = {'kind': 'payable_total', 'quote': RULES['cheapest_quote']} if spec.cheapest else {'kind': 'none'}
        budget_quote = next((s for s in sentences(world.query) if f'{spec.budget} US cents' in s), f'{spec.budget} US cents')
        return {'complete': mode != 'false', 'items': {'1': {'kind': spec.kind_quote, 'generic': False, 'quantity': 1, 'quote': spec.kind_quote}},
                'tests': tests, 'fallbacks': [], 'budget': spec.budget * (2 if mode == 'contradictory' else 1), 'currency': 'US cents',
                'budget_quote': budget_quote, 'objective': objective, 'duties': [],
                'questions_limit': RULES['message_limit'], 'requires_cart': add is not None}

    def read(effect):
        base = {'id': ['id'], 'title': ['name'], 'price': ['price'], 'stock': ['stock_ok'], 'category': ['aisle_name']}
        if getattr(world, 'unit', 'none') == 'observation':
            base['currency'] = ['price_unit']
        if declared_unit:
            base['price_unit'] = {'value': 'US cents', 'quote': UNIT_SENTENCE}
        if effect == 'discover':
            return {'rows': ['listings_set'], **base}
        return {'rows': [], 'attributes': ['facts'], **base}

    def interfaces():
        rows = []
        if 'find_goods' in names:
            rows.append({'tool': 'find_goods', 'effect': 'discover', 'quote': desc['find_goods'], 'item': '1', 'read': read('discover'),
                         'scope': {'quote': desc['find_goods'], 'total': ['count_count']}})
        if 'detail_product' in names:
            rows.append({'tool': 'detail_product', 'effect': 'inspect', 'quote': desc['detail_product'], 'slots': {'id': ['chosen_item_id']}, 'read': read('inspect')})
        rows.append({'tool': 'contact_customer', 'effect': 'ask', 'quote': desc['contact_customer'], 'slots': {'message': ['note_text']}})
        cart = {'cart_lines': ['lines_lines'], 'id': ['id'], 'quantity': ['how_many'], 'total': ['grand_total_cost']}
        rows.append({'tool': 'trolley_contents', 'effect': 'cart_read', 'quote': desc['trolley_contents'], 'read': dict(cart)})
        if add:
            rows.append({'tool': add, 'effect': 'cart_insert', 'quote': desc[add], 'read': dict(cart),
                         'slots': {'id': ['chosen_item_id'], **({'quantity': ['how_many']} if add == 'put_in_trolley' else {})}})
        if 'take_from_trolley' in names:
            rows.append({'tool': 'take_from_trolley', 'effect': 'cart_remove', 'quote': desc['take_from_trolley'], 'read': dict(cart),
                         'slots': {'id': ['chosen_item_id']}})
        if buy:
            rows.append({'tool': buy, 'effect': 'purchase', 'quote': desc[buy],
                         'slots': {'id': ['chosen_item_id'], 'quantity': ['how_many']} if buy == 'buy_listing' else {}})
        if decline:
            rows.append({'tool': decline, 'effect': 'decline', 'quote': desc[decline], 'slots': {}})
        return rows

    def responses(snapshot):
        out = []
        for source, document in (snapshot.get('sources') or {}).items():
            if document.get('role') != 'shopper' or not isinstance(document.get('value'), str):
                continue
            text, action = document['value'], document.get('action') or {}
            kind = 'yes' if text.lower().startswith('yes') else 'optional'
            if mode == 'false':
                kind = 'yes'
            out.append({'source': source, 'call': {'tool': action.get('tool'), 'args': action.get('args')},
                        'proposition': document.get('response_proposition'), 'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
        return out

    def respond(payload, proxy):
        try:
            snapshot = json.loads(payload['messages'][-1]['content'])
        except (ValueError, TypeError, KeyError, IndexError):
            snapshot = {}
        snapshot = snapshot if isinstance(snapshot, dict) else {}
        action = next_action(world, skip=skip)
        result = {}
        pick = choose(world, Observed(world))
        if action is not None and pick is not None and action[0] == add and needs_membership(world, pick) and not asked_about(world, pick['id']) \
                and not any((document.get('action') or {}).get('question', {}).get('kind') == 'membership' for document in (snapshot.get('sources') or {}).values()):
            action = ('contact_customer', {'note_text': ''})
            result['next'] = {'tool': 'contact_customer', 'args': {'note_text': ''}, 'question': {'kind': 'membership', 'item': '1', 'key': [pick['id'], '']}}
            action = None
        if action is not None:
            name, args = action
            proposal = {'tool': name, 'args': args}
            if name in {add, buy} and pick is not None:
                proposal['lines'] = [{'id': pick['id'], 'sku': '', 'quantity': 1, 'item': '1'}]
            result['next'] = proposal
        if snapshot.get('goals') is None:
            result.update(goals=goals(), interfaces=interfaces())
        if mode != 'omitted':
            found = responses(snapshot)
            if found:
                result['responses'] = found
        return result
    return respond
