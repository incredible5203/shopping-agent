"""R17 S0 phase-2 guards (non-frozen): source-owned grammar of the repaired gates.

Pure functions of ``VerificationFSM`` only (no environment, no transport):
the source step cap, thousands grouping that never leaves a fragment,
continuation and enumeration declarations, and the scoped-precondition
reading of order bans. Matched twins sit next to every safety row.
Scripted offline evidence only; no network, no paid inference.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def fsm():
    import test_independent_family_contracts  # noqa: F401  (adds the public path for the proxy import)
    spec = importlib.util.spec_from_file_location("r17_s0_grammar_agent", ROOT / "implementations/single_precision/agent.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.VerificationFSM


@pytest.mark.parametrize("text,cap", [
    ("Wrap up inside 4 steps, otherwise it doesn't count.", 4),
    ("Wrap up in fewer than 6 steps, otherwise it doesn't count.", 5),
    ("Finish in under 6 steps.", 5),
    ("Use no more than 6 steps in total.", 6),
    ("Finish within 6 steps at most.", 6),
    ("Wrap up inside 38 steps. Keep it to fewer than 7 steps.", 6),
    ("Take at least 3 steps to compare.", None),
    ("I walk about twenty minutes to work.", None),
])
def test_source_step_cap_is_the_tightest_upper_bound(fsm, text, cap):
    assert fsm.stated_step_cap(text) == cap


@pytest.mark.parametrize("text,expected", [
    ("up to 1,450 PHP", "up to 1450  PHP"),
    ("no more than 2,450 cents.", "no more than 2450  cents."),
    ("EUR 1,234,567.50 max", "EUR 1234567.50   max"),
    ("sizes 1,45 and 3,5", "sizes 1,45 and 3,5"),       # not three-digit groups: untouched
    ("ref 12,3456", "ref 12,3456"),                     # malformed grouping: untouched
])
def test_ungrouped_keeps_spans_and_never_leaves_a_fragment(fsm, text, expected):
    result = fsm.ungrouped(text)
    assert result == expected and len(result) == len(text)


@pytest.mark.parametrize("sentence,stance", [
    ("Do not proceed to checkout", "ban"),
    ("Hold off on buying anything for now", "ban"),
    ("We are not taking orders at the moment", "ban"),
    ("The customer forbids any purchase", "ban"),
    ("No checkout today", "ban"),
    ("Do not order more than once", "repeat"),
    ("Do not refresh the page while ordering", None),
    ("Purchases are final; refunds are not available", None),
])
def test_order_prohibition_owns_present_bans_and_repeat_limits(fsm, sentence, stance):
    assert fsm.order_prohibition(sentence) == stance


@pytest.mark.parametrize("declaration,multiple", [
    ("Add a variant to the cart, two per click.", True),
    ("Add a variant to the cart. You receive a brace of it.", True),
    ("Add a variant to the cart along with a matching second unit.", True),
    ("Add a variant to the cart (2).", True),
    ("Add a variant to the cart. It doubles as a save-for-later list.", False),
    ("Add a variant to the cart (a pair of earrings counts as one variant).", False),
    ("Add a variant to the cart. Each call adds one unit; a dozen calls add a dozen units.", False),
])
def test_insertion_multiplicity_twins(fsm, declaration, multiple):
    assert fsm.insertion_multiplicity(declaration) is multiple


@pytest.mark.parametrize("description,scope", [
    ("Returns the price for one variant including VAT.", "payable"),
    ("Returns the sum to be paid for one SKU.", "payable"),
    ("Calculates what the shopper spends on one variant.", "payable"),
    ("Returns the bare item price for a variant, VAT extra.", "component"),
    ("Price of one SKU, delivery not included.", "component"),
    ("Look up the catalogue price of a variant.", "component"),
])
def test_declared_amount_scope_twins(fsm, description, scope):
    assert fsm.declared_amount_scope(description) == scope


@pytest.mark.parametrize("description,complete", [
    ("Searches the entire catalogue: the pages together contain every listing that matches all of the words in q, none left out.", True),
    ("Exhaustive word search: listings matching every word of q are all returned across the pages, nothing is omitted.", True),
    ("Lists every listing in one aisle. Nothing in the aisle is omitted.", True),
    ("Search the shop listings by free text. Returns a few matching listings; pass nxt as cur to see more results.", False),
    ("Looks up goods by words. If nxt is present there may be more results: send it back as cur.", False),
])
def test_declared_enumeration_twins(fsm, description, complete):
    assert fsm.declared_enumeration(description) is complete
