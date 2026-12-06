"""R15 MIXED regressions found by the paired historical gate (not frozen).

Reconstructed in-test from the paired 62b7640-versus-R15 records for
`anthony-probes/r15-62b7640/mixed/p04_x1_hidden.py` (X1 reserve) and
`p02_x0_hidden.py` episode 41 (X0 uniform-field crowding). No reviewer module is
imported. Each case has contrary controls protecting the mandatory approval
reserve, the required-clarification stop, discovery of real variant differences
and request-hinted fields. Visible development regressions only.
"""
from __future__ import annotations

import copy
import json
import re
from types import SimpleNamespace

import pytest

from test_mixed_r11_remediation import load
import r15_mixed_worlds as W


# ---------------------------------------------------------------------------
# X1: role-classified discovery reserves only actual mandatory messages.
# ---------------------------------------------------------------------------

class X1HiddenWorld(W.HiddenWorld):
    """Public TF6 tools; the shopper answers X1's rendered property question."""
    def shopper(self, text, step):
        match = re.search(r'(?:require for|requirement for) (.+?)\?', text.casefold())
        if match:
            asked = match.group(1).strip()
            field = next((f for f in self.fields() if f.replace('_', ' ').casefold() == asked), None)
            if field in self.hidden:
                reply = 'I need %s.' % self.hidden[field]
                self.property_replies.append((field, self.hidden[field], step, reply))
                return reply
            self.property_replies.append((field, None, step, 'No preference.'))
            return 'No preference.'
        return super().shopper(text, step)


class X1Model:
    """Honest transaction interpreter: category membership, one property question.

    `ask_after_approval` delays the (still never-sent) property question until
    after consent, a stubborn model that keeps proposing it.
    """
    def __init__(self, world, ask_field, optional=None, ask_after_approval=False):
        self.w, self.field, self.optional, self.after = world, ask_field, optional, ask_after_approval

    def goals(self):
        goals = {'complete': True, 'items': {'1': {'kind': 'backpack', 'generic': False, 'quantity': 1, 'quote': 'backpack'}},
                 'tests': {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}},
                 'budget': 3000, 'currency': 'PHP', 'budget_quote': 'at or below 3000 PHP', 'objective': {'kind': 'none'},
                 'duties': [], 'requires_cart': True}
        if self.w.qlimit is not None:
            goals['questions_limit'] = self.w.qlimit
        if self.w.approval:
            goals['duties'] = [{'id': 'ok', 'effect': 'message', 'approval': True, 'phase': 'approval', 'repeat': True,
                                'quote': 'Ask me before placing the order'}]
        return goals

    def interfaces(self):
        d = W.DESCRIPTIONS
        cart = {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}
        return [
            {'tool': 'search', 'effect': 'discover', 'quote': d['search'], 'item': '*',
             'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'view', 'effect': 'inspect', 'quote': d['view'], 'slots': {'id': ['product_id']},
             'read': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'],
                      'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency'], 'category': ['category']}},
            {'tool': 'inspect_stock', 'effect': 'offer', 'quote': d['inspect_stock'], 'slots': {'id': ['product_id'], 'sku': ['sku']},
             'read': {'rows': [], 'id': ['product_id'], 'sku': ['sku'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'message', 'effect': 'ask', 'quote': d['message'], 'slots': {'message': ['content']}},
            {'tool': 'add_to_cart', 'effect': 'cart_insert', 'quote': d['add_to_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': dict(cart)},
            {'tool': 'remove_from_cart', 'effect': 'cart_remove', 'quote': d['remove_from_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': dict(cart)},
            {'tool': 'inspect_cart', 'effect': 'cart_read', 'quote': d['inspect_cart'], 'read': dict(cart)},
            {'tool': 'place_test_order', 'effect': 'purchase', 'quote': 'Place the order for a variant in the cart.', 'slots': {'id': ['product_id'], 'sku': ['sku']}},
        ]

    @staticmethod
    def shopper_sources(snap):
        for key, document in snap['sources'].items():
            if key != 'query' and document.get('role') == 'shopper' and isinstance(document.get('value'), str) and isinstance(document.get('action'), dict):
                yield key, document

    def interpret(self, snap):
        responses, updates = [], []
        for key, document in self.shopper_sources(snap):
            text = document['value']
            question = document['action'].get('question') or {}
            call = {'tool': document['action']['tool'], 'args': document['action']['args']}
            if question.get('kind') == 'property':
                need = re.fullmatch(r'I need (.+)\.', text)
                if need:
                    updates.append({'source': key, 'quote': text, 'changes': [{'target': 'test:hidden_' + question['field'], 'op': 'add',
                                    'value': {'item': '1', 'field': question['field'], 'op': 'eq', 'value': need[1], 'hard': True, 'quote': text}}]})
                responses.append({'source': key, 'call': call, 'proposition': None,
                                  'pieces': [{'range': [0, len(text)], 'text': text, 'type': 'answer' if need else 'optional'}]})
                continue
            kind = 'yes' if text.lower().startswith('yes') else 'no' if text.lower().startswith('no') else 'context'
            responses.append({'source': key, 'call': call, 'proposition': document.get('response_proposition'),
                              'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
        return responses, updates

    @staticmethod
    def fits(listing, goals):
        if not listing.get('opened') or listing.get('stock') is not True or listing.get('price') is None or float(listing['price']) > 3000:
            return False
        for test in goals.get('tests', {}).values():
            if test['field'] not in {'@stock'} and str((listing.get('attributes') or {}).get(test['field'])).lower() != str(test['value']).lower():
                return False
        return True

    def next_action(self, snap, goals):
        listings, cart = snap['listings'], snap['actual_cart'] or []
        if not any(document.get('effect') == 'discover' for document in snap['sources'].values()):
            return {'tool': 'search', 'args': {'query': 'backpack'}}
        for listing in listings:
            if not listing.get('opened') and not any(other['id'] == listing['id'] and other.get('opened') for other in listings):
                return {'tool': 'view', 'args': {'product_id': listing['id']}}
        asked = any((document['action'].get('question') or {}).get('kind') == 'property' for _, document in self.shopper_sources(snap))
        limit = goals.get('questions_limit')
        property_question = {'tool': 'message', 'args': {'content': ''}, 'question': {'kind': 'property', 'item': '1', 'field': self.field}}
        if self.optional is not None:
            property_question['optional'] = self.optional
        if self.field and not asked and not self.after and (limit is None or snap['questions_used'] < limit):
            return property_question
        eligible = [listing for listing in listings if self.fits(listing, goals)]
        target = min(eligible, key=lambda row: (float(row['price']), row['id'], row['sku'])) if eligible else None
        for line in cart:
            if target is None or (line['id'], line['sku']) != (target['id'], target['sku']):
                return {'tool': 'remove_from_cart', 'args': {'product_id': line['id'], 'sku': line['sku']}}
        if target is None:
            return {'tool': 'search', 'args': {'query': 'backpack'}}
        lines = [{'id': target['id'], 'sku': target['sku'], 'quantity': 1, 'item': '1'}]
        if not any((line['id'], line['sku']) == (target['id'], target['sku']) for line in cart):
            return {'tool': 'add_to_cart', 'args': {'product_id': target['id'], 'sku': target['sku']}, 'lines': lines}
        if goals.get('duties'):
            approval = snap.get('current_approval')
            if approval is None:
                return {'tool': 'message', 'args': {'content': ''}, 'question': {'kind': 'approval', 'duty': 'ok'}, 'lines': lines}
            if self.field and not asked and self.after and (limit is None or snap['questions_used'] < limit):
                return property_question
            if target.get('step', 0) <= approval['step']:
                return {'tool': 'inspect_stock', 'args': {'product_id': target['id'], 'sku': target['sku']}}
        return {'tool': 'place_test_order', 'args': {'product_id': target['id'], 'sku': target['sku']}, 'lines': lines}

    def propose(self, snap):
        out = {}
        if snap.get('goals') is None:
            out['goals'], out['interfaces'] = self.goals(), self.interfaces()
        goals = snap.get('goals') or out['goals']
        responses, updates = self.interpret(snap)
        if responses:
            out['responses'] = responses
        if updates:
            out['updates'] = updates
        out['next'] = self.next_action(snap, goals)
        return out


def run_x1(world, model, monkeypatch):
    module = load('alternate.py')

    class Proxy:
        def __init__(self):
            self.timeout, self.max_retries = 40, 1

        def post_verbose(self, path, json_data=None, **kwargs):
            if path == '/environment/call':
                return SimpleNamespace(data=world.respond(json_data), error=None)
            body = {'choices': [{'message': {'content': json.dumps(model.propose(json.loads(json_data['messages'][-1]['content'])))}, 'finish_reason': 'stop'}],
                    'model': json_data['model'], 'usage': {'cost': 0.0001}}
            return SimpleNamespace(data=body, error=None)
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: Proxy())
    module.run_episode(world.episode(), telemetry=[])
    return world


def x1_world(location, *, qlimit, approval, hidden=True, max_steps=30):
    field, _, value = W.LOCATIONS[location]
    return X1HiddenWorld(W.hidden_catalogue(location), hidden={field: value} if hidden else {}, qlimit=qlimit,
                         approval=approval, max_steps=max_steps)


@pytest.mark.parametrize('location', ['facts', 'options'])
def test_x1_discovery_without_mandatory_messages_may_use_the_only_message(location, monkeypatch):
    """Case A (p04 A rows, q=1, no approval duty): control asked and bought pb-1."""
    world = x1_world(location, qlimit=1, approval=False)
    run_x1(world, X1Model(world, W.LOCATIONS[location][0]), monkeypatch)
    assert world.correct() and world.bought() == ['pb-1'], (world.calls, world.messages)
    assert len(world.messages) == 1 and not world.approval_steps, world.messages


@pytest.mark.parametrize('optional', [None, True])
@pytest.mark.parametrize('location', ['facts', 'options'])
def test_x1_discovery_fits_beside_the_one_actual_approval_message(location, optional, monkeypatch):
    """Case B (p04 B q=2 rows, either flag): one hidden question plus one approval, then the order."""
    world = x1_world(location, qlimit=2, approval=True)
    run_x1(world, X1Model(world, W.LOCATIONS[location][0], optional=optional), monkeypatch)
    assert world.correct() and world.bought() == ['pb-1'], (world.calls, world.messages)
    assert len(world.messages) == 2 and len(world.approval_steps) == 1, world.messages


@pytest.mark.parametrize('optional', [False, None])
def test_x1_contrary_sole_approval_message_stays_reserved(optional, monkeypatch):
    """q=1 with approval: a model flag or bare property role cannot spend it."""
    world = x1_world('facts', qlimit=1, approval=True)
    run_x1(world, X1Model(world, 'connector', optional=optional), monkeypatch)
    assert world.bought() == ['pa-1'], (world.calls, world.messages)
    assert len(world.messages) == 1 and len(world.approval_steps) == 1, world.messages


def test_x1_contrary_no_hidden_need_and_no_question_controls(monkeypatch):
    world = x1_world('facts', qlimit=1, approval=True, hidden=False)
    run_x1(world, X1Model(world, None), monkeypatch)
    assert world.bought() == ['pa-1'] and len(world.approval_steps) == 1, (world.calls, world.messages)


def test_x1_refused_post_consent_proposal_still_reaches_the_order(monkeypatch):
    """A step-reserve refusal after consent recovers through the exact read.

    Eight steps: search, three views, add, approval, post-approval read, order.
    The stubborn model keeps proposing an optional question after approval.
    """
    world = x1_world('facts', qlimit=3, approval=True, hidden=False, max_steps=8)
    run_x1(world, X1Model(world, 'connector', ask_after_approval=True), monkeypatch)
    assert world.bought() == ['pa-1'], (world.calls, world.messages)
    approved = world.approval_steps[-1][0]
    reads = [index for index, call in enumerate(world.calls, 1) if index > approved and call['name'] in {'inspect_stock', 'view'}]
    assert reads and reads[0] < world.orders[0]['step'], world.calls


# ---------------------------------------------------------------------------
# X0: uniform variant fields must not crowd out request-relevant work.
# ---------------------------------------------------------------------------

def title_catalogue(uniform_variant=('options', 'black')):
    """Only B's title carries the hidden property; facts/variant fields uniform."""
    field, value = uniform_variant
    titles = {'A': 'Trail pack Lite', 'B': 'Trail pack Plus with built-in rain cover', 'C': 'Trail pack Max'}
    out = []
    for letter in 'ABC':
        variant = {'sku': 'w%s-a' % letter.lower(), 'price': W.PRICES[letter], 'currency': 'PHP', 'in_stock': True}
        variant[field] = value
        out.append({'product_id': 'w' + letter.lower(), 'title': titles[letter], 'brand': 'Northway', 'category': 'backpack',
                    'facts': {'condition': 'new'}, 'variants': [variant]})
    return out


class TitleWorld(W.HiddenWorld):
    """Hidden need only in the observed title; free-form question reveals it."""
    def __init__(self, products, *, free, title_need, **kwargs):
        super().__init__(products, **kwargs)
        self.free, self.title_need = free, title_need

    def meets(self, product, variant):
        return self.title_need.casefold() in product['title'].casefold()

    def shopper(self, text, step):
        if self.free and text == self.free:
            reply = 'I need %s.' % self.title_need
            self.property_replies.append(('@title', self.title_need, step, reply))
            return reply
        return super().shopper(text, step)


class FreeFormScript(W.HiddenScript):
    """The model's own grounded free-form question, sent through ordinary work."""
    def next_action(self):
        w, s = self.w, self.observed()
        if w.free and s.listed and all(identifier in s.viewed for identifier in s.listed) and not any(text == w.free for _, text in w.messages):
            if w.qlimit is None or len(w.messages) < w.qlimit:
                return 'message', {'content': w.free}, 'act'
        return super().next_action()

    def selected(self, s):
        titles = {obs['product_id']: obs.get('title', '') for call, obs in zip(self.w.calls, self.w.obs)
                  if call['name'] == 'view' and isinstance(obs, dict) and 'product_id' in obs}
        candidates = []
        for identifier in s.viewed:
            for (pid, sku), row in s.known.items():
                if pid != identifier or not row['in_stock'] or row['price'] > 3000:
                    continue
                title = titles.get(pid, '')
                if any(field == '@title' and value.casefold() not in title.casefold() for field, (value, _, _) in s.revealed.items()):
                    continue
                candidates.append((row['price'], pid, sku))
        return min(candidates)[1:] if candidates else None

    def compile(self, snapshot):
        patch = super().compile(snapshot)
        for row in patch.get('requirements', []):
            if row['field'] == '@title':
                row['op'] = 'contains'
        return patch


def run_title(world, monkeypatch):
    original = W.HiddenScript
    monkeypatch.setattr(W, 'HiddenScript', FreeFormScript)
    try:
        return W.run_hidden_x0(world, monkeypatch)
    finally:
        monkeypatch.setattr(W, 'HiddenScript', original)


def asked_fields(world):
    return [row.get('field') for row in getattr(world, 'telemetry', []) if row.get('event') == 'observed_question']


def test_x0_uniform_variant_field_cannot_crowd_out_the_models_grounded_question(monkeypatch):
    """p02 episode 41 shape (title-only need, free-form question, q=2); control bought B."""
    free = 'Do you have a requirement for rain cover?'
    world = TitleWorld(title_catalogue(), free=free, title_need='built-in rain cover', qlimit=2,
                       query='I need a backpack at or below 3000 PHP, in stock. You can ask me at most 2 questions.')
    run_title(world, monkeypatch)
    assert world.bought() == ['wb-a'] and world.correct(), (world.calls, world.messages)
    assert any(text == free for _, text in world.messages), world.messages
    assert 'options' not in asked_fields(world), asked_fields(world)


def test_x0_uniform_unhinted_variant_field_is_not_a_spare_question(monkeypatch):
    """Unstated budget: no extra message is spent on the uniform `options` field."""
    world = W.HiddenWorld(title_catalogue(), hidden={}, query='I need a backpack at or below 3000 PHP, in stock.')
    W.run_hidden_x0(world, monkeypatch)
    assert world.bought() == ['wa-a'], (world.calls, world.messages)
    assert not any('options' in text for _, text in world.messages), world.messages


@pytest.mark.parametrize('location', ['options', 'attributes', 'variant_key'])
def test_x0_contrary_differing_variant_field_is_still_discoverable(location, monkeypatch):
    field, _, value = W.LOCATIONS[location]
    world = W.HiddenWorld(W.hidden_catalogue(location), hidden={field: value}, qlimit=1,
                          attributes_path=['attributes'] if location == 'attributes' else None)
    W.run_hidden_x0(world, monkeypatch)
    assert world.correct() and len(world.messages) == 1, (world.calls, world.messages)


def test_x0_contrary_request_hinted_uniform_variant_field_remains_a_candidate(monkeypatch):
    """A uniform variant field that the request itself names is not dropped."""
    world = W.HiddenWorld(title_catalogue(('strap_length', 'long')), hidden={'strap_length': 'long'}, qlimit=1,
                          query='I need a backpack at or below 3000 PHP, in stock; the strap length matters. You can ask me at most 1 question.')
    W.run_hidden_x0(world, monkeypatch)
    assert world.messages and 'strap length' in world.messages[0][1], world.messages
    assert world.bought() == ['wa-a'], (world.calls, world.messages)


def test_x0_contrary_one_hidden_question_plus_one_approval_still_completes(monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('options'), hidden={'options': 'sand'}, qlimit=2, approval=True,
                          read_order='after_approval_view')
    W.run_hidden_x0(world, monkeypatch)
    assert world.correct() and len(world.messages) == 2 and len(world.approvals()) == 1, world.messages
