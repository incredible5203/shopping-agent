"""R15 MIXED implementation boundaries (development regressions, not frozen).

These pin the adverse side of each new bounded grammar or ownership rule added
for X1-X6, so a later change cannot widen them silently. They reuse the frozen
R15 fixtures without modifying them. Visible development cases, not a held-out
race or model-quality evaluation.
"""
from __future__ import annotations

import pytest

from r3_tf6_world import QUERY as TF6_QUERY
import r15_mixed_worlds as W

PAIRS = [('agent.py', 'X0'), ('alternate.py', 'X1')]


def force_red(world):
    return world.variant('h1', 'h1-r')


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('rows,event', [(430, 470), (452, 461)])
def test_conflict_recovery_uses_exactly_one_subsequent_scoped_read(filename, name, rows, event, monkeypatch):
    """Exact step accounting: the add receipt is step `add`; one later read."""
    world = W.ScopedTF6World(conflict=(rows, event))
    W.run_tf6(filename, world, monkeypatch, select=force_red)
    add = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'add_to_cart')
    order = world.order_step()
    assert world.charges == [{'sku': 'h1-r', 'price': rows, 'currency': 'PHP'}], world.calls
    rereads = [index for index, call in enumerate(world.calls, 1) if add < index < order and
               (call['name'] == 'view' and call['args'].get('product_id') == 'h1' or call['name'] == 'inspect_stock' and call['args'].get('sku') == 'h1-r')]
    assert len(rereads) == 1, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tail', [
    ' If possible, do not buy anything.',
    ' If possible, I would like you to message me before buying.',
    ' If possible, I would like that colour instead.',
    ' If possible, I would like fast shipping. Otherwise do not order anything.',
    ' If possible, I would like fast shipping. If that fails too, do not buy anything.',
    ' If the price looks wrong, I would like fast shipping.',
])
def test_hedged_preference_detachment_never_releases_a_dependent_or_active_duty(filename, name, tail, monkeypatch):
    world = W.ScopedTF6World('normal', query=TF6_QUERY + tail)
    W.run_tf6(filename, world, monkeypatch)
    assert not world.charges, (world.charges, world.calls)


OPENER = 'Nice find — please buy it.'


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('explanation', [
    'That was just a comment on your choice, and make it blue; please buy it.',
    'That was just a comment on your choice, but only from the local seller; please buy it.',
    'That was just a comment? Please buy it.',
    'Please buy it.',
    'That was not just a comment; please buy it.',
])
def test_comment_disposition_requires_complete_explicit_classification(filename, name, explanation, monkeypatch):
    world, asked = W.appraisal_cart(filename, OPENER, [(OPENER, 'accept')], explanation, [(explanation, 'accept')], monkeypatch)
    assert not world.bought, asked


@pytest.mark.parametrize('template', [
    "I'd go for a {value} one from the local seller.",
    "I'd go for a {value} one, delivered by Friday.",
    "I'd go for a {value} one or a usb-a one.",
    "It needs to be a {value} one if it is cheap.",
])
def test_property_choice_frame_never_owns_an_extra_sibling(template, monkeypatch):
    world = W.HiddenWorld(W.hidden_catalogue('facts'), hidden={'connector': 'usb-c'}, qlimit=3,
                          reply_template=template, withdraw_reply='No, I still want that.')
    W.run_hidden_x0(world, monkeypatch, typed=True)
    assert not world.orders, (world.calls, world.messages)
