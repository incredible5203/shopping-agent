"""R19 package 8 for X0 (`mixed_adaptive.orchestrator.v32`): the "<value> <field>" fold is removed.

Packages 4-7 added a fold in `fold_observed_shape` that replaced an `eq`/`one_of` record's unobserved value with a
value the request names beside the field ("it's the single pack type I want", t-3254). Three independent reviews
(`x0-package5-review.md`, `x0-package6-review.md`, `x0-package7-review.md`) each found wordings where the fold took a
value the shopper rejects, compares against or attributes to someone else, and an honest model then bought it. The
fold is deleted: the record keeps the model's value, as on v27. On t-3254's recorded shapes that costs the
completion, never an order; the unmodified t-3254 world stays correct (`test_six_candidate_r19_x0_package7.py`).

Offline: no network, no paid inference.
"""
from __future__ import annotations

import pytest

from test_six_candidate_r19_x0_package7 import BUDGET, _fold, x0  # noqa: F401  (x0 is a module fixture)


def test_identity_is_v32(x0):
    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 32


def test_the_fold_is_gone(x0):
    assert 'named.pop()' not in open(x0.__file__, encoding='utf-8').read()


REJECTING = [   # x0-package7-review.md, s2_want_suffix.py: each names "single pack type I want/need" but rejects it
    "The single pack type I want is sold out so get me a six-pack cola.",
    "I want a six-pack cola since the single pack type I want is sold out.",
    "My brother thinks the single pack type I want is too small so get me a six-pack cola.",
    "My brother says the single pack type I need is fine but I want a six-pack cola.",
    "I want a six-pack cola because the single pack type I want to quit is wasteful.",
    "Get me a six-pack cola since the single pack type I need to cut back on wastes cans.",
    "I want a six-pack cola and the single pack type I want gone from my fridge.",
    "I used to think the single pack type I need was enough but now I want a six-pack cola.",
    "Get a six-pack cola because the single pack type I'm after is for the office next week.",
    "You might guess the single pack type I want but get me a six-pack cola.",
    "I need a cola. The single pack type I want to quit is wasteful. Get me a six-pack.",
    "I want a six-pack cola because the single pack type is too small.",
    "My brother buys the single pack type but I want a six-pack cola.",
]


@pytest.mark.parametrize('query', REJECTING)
@pytest.mark.parametrize('whole', [False, True], ids=['value-quote', 'sentence-quote'])
def test_a_rejected_value_beside_the_field_never_replaces_the_model_value(x0, query, whole):
    text = query + BUDGET
    quote = query if whole else 'six-pack'
    state, row = _fold(x0, text, quote, 'six-pack')
    assert (row['op'], row['value']) == ('eq', 'six-pack')
    assert state.compare_requirement(row, 'single') is not True
