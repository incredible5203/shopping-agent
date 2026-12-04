"""Cosmetic binding names must not manufacture a different architecture."""
import pytest

from candidate_structure import architecture_hash


@pytest.mark.parametrize("source,old,new", [
    ("def f(x):\n try: return x['y']\n except ValueError as caught: return str(caught)\n", "caught", "failure"),
    ("from decimal import Decimal as Amount\ndef f(x): return Amount(x)\n", "Amount", "Quantity"),
    ("total = 1\ndef f():\n global total\n total += 1\n return total\n", "total", "count"),
    ("def f():\n total=0\n def g():\n  nonlocal total\n  total+=1\n return g\n", "total", "count"),
    ("def f(x):\n match x:\n  case {'x': captured, **rest}: return captured, rest\n", "captured", "value"),
    ("def f(x):\n match x:\n  case [*captured]: return captured\n", "captured", "values"),
])
def test_renaming_bound_variables_keeps_architecture(source, old, new):
    assert architecture_hash(source.encode()) == architecture_hash(source.replace(old, new).encode())


def test_changing_imported_symbol_keeps_semantic_structure_distinct():
    assert architecture_hash(b"from decimal import Decimal\n") != architecture_hash(b"from collections import Counter\n")
