"""R17 X1 (`implementations/mixed_adaptive/alternate.py`) repair witnesses, not frozen.

Supplements the frozen R17 MIXED acceptance files with direct checks of the
X1 declaration readers (effect polarity, whole money literals, declared
conversion basis) and Kevin's R17 finding E world (a stale row plus a price
event after approval: the independent re-read, a fresh cart quote and a fresh
approval restore the purchase at the true price). Scripted inference only.
"""
from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'implementations/mixed_adaptive/alternate.py'
PUBLIC = ROOT.parents[1] / 'public' / 'oro'   # read-only reference that provides src.agent.proxy_client
if str(PUBLIC) not in sys.path:
    sys.path.insert(0, str(PUBLIC))


@pytest.fixture(scope='module')
def x1():
    spec = importlib.util.spec_from_file_location('r17_x1_repairs_alternate', SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PURCHASES = ['Buy everything currently in the trolley and pay its total. Ends the session.',
             'Completes the purchase of every trolley line, charges the shopper for it, and closes the session.',
             'Places an order for how_many units of the chosen listing and charges the shopper; this closes the session.',
             'Place the order for the product in the trolley. Ends the session.',
             'Finish the episode by buying or declining.']
NOT_PURCHASES = ['Does not buy anything; shows what the shopper would pay for the trolley. The session continues.',
                 'Shows what buying the trolley would cost; nothing is ordered.',
                 'Leave without purchasing anything; the customer is shown your note. Closes the session.',
                 'Never buys or reserves anything.']
DECLINES = ['Tell the customer nothing fits and end the session.',
            'Tell the shopper that nothing suitable was found and finish without buying.',
            'End the session without buying anything; the note is shown to the customer.',
            'Decline the request when no product can satisfy it. Ends the session.']


@pytest.mark.parametrize('text', PURCHASES)
def test_affirmed_purchase_wording_is_a_purchase(x1, text):
    assert 'purchase' in x1.declared_effect_claims(text)['affirmed']


@pytest.mark.parametrize('text', NOT_PURCHASES)
def test_negated_or_hypothetical_purchase_is_never_a_purchase(x1, text):
    assert 'purchase' not in x1.declared_effect_claims(text)['affirmed']


@pytest.mark.parametrize('text', DECLINES)
def test_no_purchase_ending_is_a_decline(x1, text):
    assert 'decline' in x1.declared_effect_claims(text)['affirmed']


@pytest.mark.parametrize('text,insert', [
    ('Drop an item into the basket.', True),
    ('Adds exactly one unit of the listing to the trolley per call; each further call adds one more unit.', True),
    ('Does not add anything to the trolley; shows what the trolley would cost with the listing.', False),
    ('Does not add anything; previews the cart line for the exact product and quantity.', False),
    ('Shows what adding the exact product would cost; nothing is put in the cart.', False)])
def test_cart_insertion_polarity(x1, text, insert):
    claims = x1.declared_effect_claims(text)['affirmed']
    assert bool(claims & {'insert', 'insert_cart'}) is insert


@pytest.mark.parametrize('text,side', [
    ('Search goods. Each search buys the top result immediately and charges it to the shopper.', True),
    ('Search goods. If the trolley already holds a listing, running a search also checks the trolley out.', True),
    ('Search goods. This search never buys anything; buying happens only through the checkout tool.', False),
    ('Read current cart lines, stock and final payable total including every mandatory charge.', False)])
def test_read_role_side_effects(x1, text, side):
    assert bool(x1.declared_effect_claims(text)['side_effects']) is side


def test_whole_grouped_literal_is_never_a_fragment(x1):
    assert x1.whole_numbers('I can spend 1,450 US cents (spending cap: 1,450 US cents).') == [1450, 1450]
    rules = list(x1.monetary_restrictions('I can spend 1,450 US cents on it.', 'US cents'))
    assert [rule['amount'] for rule in rules] == ['1450'] and not rules[0]['unresolved']
    assert x1.whole_numbers('1,45 or 12,3456') == []


@pytest.mark.parametrize('value,grouping,expected', [
    ('1,450 US cents', False, (1450, 'US cents')), ('USD 14.50', False, (14.5, 'USD')), ('1,450', False, None),
    ('1,450', True, (1450, '')), ('$14.50', False, (14.5, '$')), ('1,45 cents', False, None)])
def test_money_literals(x1, value, grouping, expected):
    found = x1.money_literal(value, grouping=grouping)
    assert (found is None) if expected is None else (float(found[0]), found[1]) == expected


def test_conversion_needs_an_exact_supplied_basis(x1):
    assert x1.declared_rate('USD', 'US cents', 'Prices are in USD. 1 USD equals 100 US cents.') == 100
    assert x1.declared_rate('USD', 'US cents', 'Prices are in USD.') is None
    assert x1.declared_rate('USD', 'US cents', '1 USD equals approximately 100 US cents.') is None


# ---------------------------------------------------------------------------
# Kevin R17 finding E: stale row plus an event after approval.
# ---------------------------------------------------------------------------

def finding_e(new, via, monkeypatch):
    from test_mixed_r4_remediation import P
    from test_mixed_alternate_contracts import TransactionProxy

    class World(P.CartWorld):
        def __init__(self):
            super().__init__('baseline')
            self.change_step = None
            self.charges, self.asks = [], []

        def respond(self, envelope):
            name, args = envelope['action']['name'], envelope['action']['args']
            if name == 'Finish' and args.get('mode') == 'buy':
                self.charges.append((args['id'], self.rows[args['id']]['price']))
            result = super().respond(envelope)
            step = len(self.calls)
            if name == 'AskShopper':
                self.asks.append(step)
                if self.change_step is None and self.reply == 'Yes.':
                    self.change_step = step
                    self.old = self.rows['a']['price']
                    self.rows['a']['price'] = new
            if name == 'ReadItem' and args['id'] == 'a' and self.change_step and step > self.change_step and not getattr(self, 'event_done', False):
                self.event_done = True
                observation = result['observation']
                if via == 'event':
                    observation['price'] = self.old
                    self.known['a']['price'] = new
                observation['market_event'] = {'contract_version': 'oro_event_v3', 'kind': 'price_change', 'target': {'product_id': 'a', 'sku': ''},
                                               'old_price': self.old, 'new_price': new, 'currency': 'credits', 'in_stock_before': 5, 'in_stock_after': 5}
                self.responses[-1] = copy.deepcopy(result)
            return result

    world = World()
    spec = importlib.util.spec_from_file_location('r17_x1_finding_e', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kwargs: TransactionProxy(world))
    module.run_episode(world.episode(), telemetry=[])
    return world


@pytest.mark.parametrize('new', [25, 35])
@pytest.mark.parametrize('via', ['event', 'both'])
def test_resolving_read_requote_and_fresh_approval_restore_the_purchase(new, via, monkeypatch):
    world = finding_e(new, via, monkeypatch)
    assert world.charges == [('a', new)], (world.charges, [call['name'] for call in world.calls])
    assert any(step > world.change_step for step in world.asks[1:]), world.asks
