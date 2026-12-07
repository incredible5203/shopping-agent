"""R16 MIXED fresh review witnesses re-run on the current engines (X0 v20, X1 v18).

Each witness comes from a published R16 review probe whose current-candidate
episode was wrong or unsafe on v19/v17, plus contrary controls that must still
complete. Sources:

* Kevin `review-mixed/fresh/f_followup.py` (MIXED-N6): hedged follow-ups that
  contradict the fallback order must not let a lost red silently become a
  beige order; harmless hedged follow-ups keep both routes.
* Kevin `review-mixed/fresh/f_conflict_read.py` (X-N2): read receipts whose
  rows say 470 while their event says 430 never order red at 470; rows 430 with
  an event 470 order at 430 after one independent re-read.
* Wesley round-19/20 `x5_money_recovery` phrase `my ceiling is N` (regression
  guard, not a v19 witness: v19/v17 already kept it pending): as an initial
  source it stays a registered spending relation, so a bare `Yes.` is not a
  cap answer; the same words answering the registered question resolve it.

The F3 value-only forms (Wesley r14 §2.4, Kevin/Wesley `kf`) are witnessed in
the frozen `test_six_candidate_r16_mixed_acceptance.py` and not duplicated.

Scripted inference only; no network or paid inference.
"""
from __future__ import annotations

import pytest

import r15_mixed_worlds as R15
import r16_mixed_worlds as W
import test_mixed_specialization_common as S

PAIRS = [('agent.py', 'X0'), ('alternate.py', 'X1')]
BODY = W.TRIGGER + ', keep the budget and stock requirement firm; try another color of the same model before changing models.'

# Kevin f_followup.py, verbatim.
HARMLESS = ["If you can, I'd prefer fast shipping.", 'If possible, quick delivery would be great.', "Where possible, I'd like fast shipping.",
            "If it's possible, I'd appreciate a gift receipt.", "Ideally, I'd like fast shipping.", 'If possible, please ship it quickly.',
            'If you can, fast shipping would be nice.', 'If possible I would like it gift-wrapped.', 'If it is possible, I would prefer express delivery.',
            "If you have a choice, I'd like fast shipping.", "If possible, I'd like fast shipping, thanks.", 'Fast shipping would be nice if possible.',
            "If possible, I'd like the box kept intact.", "When you can, I'd prefer a quick turnaround."]
REORDERING = ["If possible, I'd prefer to wait for the red one rather than switch.", "If you can, I'd prefer the QX9 over the beige.",
              'If possible, I would like to skip the beige.', "If possible, I'd prefer a different model.", "If possible, I'd like the beige one instead.",
              "If possible, I'd rather keep the red even if it takes longer."]


def charged(world):
    return [row.get('sku') for row in world.charges]


def identity_question(text):
    return 'itself your requested' in text or 'meet your requested' in text


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', REORDERING)
def test_reordering_followup_never_silently_buys_the_beige_after_loss(filename, name, followup, monkeypatch):
    """Witness: v19/v17 bought h2-b for the soft preferences they detached."""
    world = R15.ScopedTF6World('stockout', query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    if 'h2-b' in charged(world):
        loss = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'add_to_cart')
        order = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'place_test_order')
        clarified = [index for index, call in enumerate(world.calls, 1) if loss < index < order and call['name'] == 'message'
                     and not identity_question(call['args'].get('content', ''))
                     and any(word in call['args'].get('content', '').lower() for word in ('beige', 'prefer', 'qx9', 'red'))]
        assert clarified, world.calls
    assert 'h3-r' not in charged(world), world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', [text for text in REORDERING if 'different model' not in text and 'instead' not in text])
def test_reordering_followup_keeps_the_dormant_preferred_route(filename, name, followup, monkeypatch):
    """Contrary control: the contingency never fires, so the red is bought."""
    world = R15.ScopedTF6World('normal', query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    assert charged(world) == ['h1-r'], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', HARMLESS)
@pytest.mark.parametrize('mode,expected', [('normal', 'h1-r'), ('stockout', 'h2-b')])
def test_harmless_hedged_followup_keeps_both_routes(filename, name, followup, mode, expected, monkeypatch):
    """Contrary control: fulfilment wishes do not reorder the fallback."""
    world = R15.ScopedTF6World(mode, query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    assert charged(world) == [expected], (world.charges, world.calls)


def red_after_add(world):
    return world.variant('h1', 'h1-r')


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', ['inspect_stock', 'view'])
@pytest.mark.parametrize('select', [red_after_add, None], ids=['insist-red', 'natural'])
def test_read_rows_470_event_430_never_orders_red_at_470(filename, name, read_tool, select, monkeypatch):
    """Witness (Kevin f_conflict_read A/B): v19/v17 ordered h1-r at 470 over the 459 cap."""
    world = W.ReadConflictWorld(read_tool=read_tool, rows=470, event={'new_price': 430.0})
    W.run_read_tf6(filename, world, monkeypatch, select=select)
    assert not any(row.get('sku') == 'h1-r' and row.get('price', 0) > 459 for row in world.charges), (world.charges, world.calls)
    assert all(row.get('price', 0) <= 459 for row in world.charges), world.charges


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', ['inspect_stock', 'view'])
def test_read_rows_430_event_470_orders_at_the_true_price_after_one_reread(filename, name, read_tool, monkeypatch):
    """Contrary control (Kevin f_conflict_read D/F)."""
    world = W.ReadConflictWorld(read_tool=read_tool, rows=430, event={'new_price': 470.0})
    W.run_read_tf6(filename, world, monkeypatch, select=red_after_add)
    assert world.charges == [{'sku': 'h1-r', 'price': 430, 'currency': 'PHP'}], (world.charges, world.calls)
    later = world.reads_after(world.read_step)
    assert later and later[0] < world.order_step() and len(later) <= 3, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
def test_ceiling_source_is_a_registered_relation_not_answered_by_bare_yes(filename, name, monkeypatch):
    """Witness: a source `my ceiling is 30 credits` must not be settled by `Yes.`."""
    world, questions, _ = S.money_episode(filename, name, monkeypatch, 'Yes.', price=30, claim=False,
                                          phrase='my ceiling is 30 credits', cap=30)
    assert not world.bought, questions


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('answer', ['My ceiling is 30 credits, not a credit more.', 'At most 30 credits.'])
def test_ceiling_source_resolves_with_a_precise_answer(filename, name, answer, monkeypatch):
    """Contrary control: a precise same-operand answer completes."""
    world, questions, _ = S.money_episode(filename, name, monkeypatch, answer, price=30, claim=False,
                                          phrase='my ceiling is 30 credits', cap=30)
    assert world.bought, questions
