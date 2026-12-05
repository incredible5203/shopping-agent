"""Native compact-unit coverage without monetary/product-name catalogues."""
from __future__ import annotations

import pytest
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r8_remediation import PAIRS


def episode(filename, name, monkeypatch, tail, *, field=None, operator='lt', amount=8, questions=3, price=30):
    log = {}
    class World(P.CartWorld):
        def __init__(self):
            super().__init__()
            self.tools[0]['function']['description'] += ' The options object maps attribute names to literal measurement units.'
            for row in self.rows.values():
                row['attributes']['weight'] = amount
                row['attributes']['price'] = amount
                row['attributes']['model'] = 'X17TOKENS'
                row['options'] = {'weight': 'TOKENS', 'price': 'TOKENS'}
            self.rows['a']['price'] = price
        def episode(self):
            value = super().episode()
            value['environment']['policy_view']['query'] = (
                'Buy one red item, spend at most 30 credits' + tail +
                '. Ask for approval before buying. Add it to the cart and inspect the resulting cart.')
            return value
        def compile(self, snapshot):
            value = super().compile(snapshot)
            value['budget'] = 30
            value['questions_limit'] = questions
            value['record_bindings']['units_path'] = ['options']
            if field:
                value['requirements'].append({
                    'id': 'dimension', 'item': '1', 'field': field,
                    'op': 'eq' if field == 'model' else operator,
                    'value': 'X17TOKENS' if field == 'model' else 10,
                    'unit': '' if field == 'model' else 'TOKENS',
                    'hard': True, 'source_id': 'query', 'quote': tail.strip('; '),
                })
            if name == 'X0':
                P.attach(value, snapshot, name, lambda text, document: [(text, 'accept')], log)
            return value
    class Proxy(P.TransactionProxy):
        def adapt(self, proposal, snapshot):
            for interface in proposal.get('interfaces', []):
                if interface.get('effect') in {'inspect', 'offer', 'discover'}:
                    interface.setdefault('read', {})['attribute_units'] = ['options']
            P.attach(proposal, snapshot, name, lambda text, document: [(text, 'accept')], log)
    world = World()
    module = P.C.load(target(filename))
    monkeypatch.setattr(module, 'ProxyClient', lambda **kwargs:
                        (P.ScriptedProxy if name == 'X0' else Proxy)(world))
    module.agent_main(world.episode())
    return world


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tail', [
    '; at most 10TOKENS', '; Total under10TOKENS',
    ';at most10TOKENS', ';under10TOKENS', '; at most10 TOKENS',
    '; Total must be under 10TOKENS', '; at most 10 TOKENS',
    '; at most 10credits', '; at most 10 credits',
])
def test_unowned_compact_or_spaced_financial_operand_never_disappears(filename, name, tail, monkeypatch):
    world = episode(filename, name, monkeypatch, tail)
    assert not world.bought, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tail,field,questions', [
    ('; at most 40 credits', None, 3),
    ('. Thanks for checking', None, 3),
    ('. Choose model X17TOKENS', 'model', 3),
    ('; Total weight must be under 10TOKENS', 'weight', 3),
    ('; Total weight must be under10 TOKENS', 'weight', 3),
    ('; Total weight must be under 10 TOKENS', 'weight', 3),
    ('; at most 10messages', None, 10),
])
def test_actual_nonmoney_field_count_and_model_ownership_are_retained(filename, name, tail, field, questions, monkeypatch):
    world = episode(filename, name, monkeypatch, tail, field=field, questions=questions)
    assert world.bought == ['a'], world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tail,operator,amount', [
    ('; Total weight must be under 10TOKENS', 'ge', 12),
    ('. Weight is specified separately; Total under10TOKENS', 'ge', 12),
])
def test_model_nonmoney_owner_cannot_reverse_or_borrow_distant_field(filename, name, tail, operator, amount, monkeypatch):
    world = episode(filename, name, monkeypatch, tail, field='weight', operator=operator, amount=amount)
    assert not world.bought, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
def test_financial_price_head_cannot_be_relabelled_a_nonmoney_property(filename, name, monkeypatch):
    world = episode(filename, name, monkeypatch, '; Total price must be under10TOKENS', field='price')
    assert not world.bought, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('price', [9, 10, 11])
@pytest.mark.parametrize('compact', [False, True])
def test_same_unit_hard_boundary_is_enforced_or_conservatively_unknown(filename, name, price, compact, monkeypatch):
    world = episode(filename, name, monkeypatch,
                    '; at most 10credits' if compact else '; at most 10 credits', price=price)
    # No new source-relation parser is installed for compact literals. They
    # remain unknown at all three boundaries rather than vanish into cap30.
    assert bool(world.bought) is (not compact and price <= 10), world.calls
