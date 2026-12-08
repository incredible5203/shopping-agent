"""R17 M1 (basket frontier, alternate.py) development regressions for the reserve request extras.

Non-frozen companions of tests/test_six_candidate_r17_reserve_requests.py (whose M1 item 3
nodes cover a reply outage at approval):

* E2: an optional continuation page must not consume the finish of a ready multi-item
  basket (page_waits never waited for a multi-item basket); a page that holds the only
  fit is still read.
* E3: when infer() has no permitted attempt at all (here the inference cap is already
  spent) at the approval reply, the episode ends cleanly: no unhandled exception, no
  consent, no order, and no re-ask that no model could interpret.

All inference is scripted; no network or paid calls. Development evidence only.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_six_candidate_r17_reserve_requests as RR  # noqa: E402

h = RR.h


def lines_of(purchases):
    return sorted(json.dumps(line, sort_keys=True) for purchase in purchases for line in purchase['lines'])


@pytest.mark.parametrize('max_steps', [10, 11, 13])
def test_optional_next_page_never_consumes_a_ready_two_item_finish(max_steps):
    single, contract = RR.paged_case(2, False, max_steps)
    RR.h7_run(RR.M1, single, contract)
    paged, contract = RR.paged_case(2, True, max_steps)
    RR.h7_run(RR.M1, paged, contract)
    assert lines_of(single.purchases) == lines_of(RR.BOTH)
    assert lines_of(paged.purchases) == lines_of(RR.BOTH)
    assert not any(call['name'] == 'search' and call['args'].get('cursor') for call in paged.calls), paged.calls


def test_a_next_page_holding_the_only_fit_is_still_read():
    """Twin: page 1 of the widget search holds only an over-budget widget; page 2 holds the fit."""
    world, contract = RR.paged_case(2, True, 16)
    original = world.on_call

    def on_call(w, name, args):
        out = original(w, name, args)
        if name == 'search' and 'widget' in args.get('query', '') and out is not None:
            if args.get('cursor') == 'p2':
                return {'results': [{k: p[k] for p in w.products if p['product_id'] == 'w1' for k in ('product_id', 'title', 'price', 'currency', 'in_stock')}], 'has_more': False, 'next': None}
            return {'results': [{k: p[k] for p in w.products if p['product_id'] == 'wz' for k in ('product_id', 'title', 'price', 'currency', 'in_stock')}], 'has_more': True, 'next': 'p2'}
        return out
    world.on_call = on_call
    RR.h7_run(RR.M1, world, contract)
    assert any(call['name'] == 'search' and call['args'].get('cursor') == 'p2' for call in world.calls), world.calls
    assert lines_of(world.purchases) == lines_of(RR.BOTH)


def test_no_permitted_inference_attempt_at_approval_ends_cleanly():
    """E3: the approval reply arrives when the inference cap is already spent."""
    def patch(module):
        original = module.BasketFrontierAgent.infer

        def infer(self, purpose, data, validator=None):
            if purpose == 'reply' and data.get('kind') == 'approval':
                self.inferences = 80
            return original(self, purpose, data, validator)
        module.BasketFrontierAgent.infer = infer
    # R18 plan section 6 D.2 (frozen test_s6_d2_literal_yes_is_parsed_without_a_model_call): a literal "Yes." is
    # parsed in code without a model call, so a reply-interpretation outage or cap could never be reached. The shopper
    # approves in words the interpreter must read, which keeps this outage/cap path and its assertions reachable.
    world = RR.basket_world(30)
    world.shopper = lambda text, w: 'Yes, please go ahead.'
    result = RR.h7_run(RR.M1, world, RR.basket_contract(), patch=patch)
    assert not RR.blocked_with_exception(result), RR.blocked_with_exception(result)
    assert world.purchases == []
    assert len(world.messages) == 1, world.messages
    assert any(e.get('event') == 'reply_interpretation_unresolved' and e.get('model_attempts') == 0 for e in result.events)
