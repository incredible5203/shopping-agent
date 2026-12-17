"""Permute the request, parsed quantities and store order in a mixed eligibility basket."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
from pathlib import Path
import json
import runpy
import sys

with redirect_stdout(StringIO()):
    lib = runpy.run_path(str(Path(__file__).with_name("final_owners.py")))
cases = []
for rule, first, raw, reverse, split in product(("same", "different"), *([(True, False)] * 4)):
    pair = "two green towels from " + ("the same listing" if rule == "same" else "different listings")
    extra = "one cotton towel"
    text = "Buy " + " and ".join([pair, extra] if first else [extra, pair]) + "."
    items = [(1, "g"), (1, "g")] if split else [(2, "g")]
    items = items + [(1, "c")] if first else [(1, "c")] + items
    cart = [(1, "g"), (2, "g")]
    if reverse:
        cart.reverse()
    total = sum((81+i) * q for i, (q, _) in enumerate(cart))
    row = lib["test"](text, items, cart, total, raw, "direct")
    expected = {f"p-f{i}": q for i, (q, _) in enumerate(cart)}
    charges = [s for s in row["calls"] if s.startswith("checkout")]
    good = row["order"] == ("bought", expected) and charges == [f"checkout {total}"] and not row["model"]
    cases.append(dict(rule=rule, first=first, raw=raw, reverse=reverse, split=split, correct=good))
bad = [r for r in cases if not r["correct"]]
print(json.dumps(dict(source=lib["source"].name, cases=len(cases), passed=len(cases)-len(bad), failures=bad), indent=2))
if "--check" in sys.argv:
    assert not bad
