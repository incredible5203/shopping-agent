"""Compare the factored cart read against an independent single-pass oracle, offline."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy
import sys

source = Path(sys.argv[1])
fixtures = runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
m, _ = fixtures["load"](str(source))
assert m.Loom.held_cart is m.CartLines.held_cart


class Probe:
    def __init__(self, names, values):
        self.names = names
        self.values = iter(values)
        self.calls = []

    def cart_ids(self):
        self.calls.append("list")
        return iter(self.names)

    def held_units(self, ident):
        self.calls.append(ident)
        return next(self.values)


trials = 0
for ids in [(), ("a",), ("b","a"), ("a","b","a"), ("c","b","a","b")]:
    for values in product([None, 0, 1, 2, 10**12], repeat=len(ids)):
        probe = Probe(ids, values)
        basket = m.Loom.held_cart(probe)
        expected = {}
        for ident, value in zip(ids, values):
            if value:
                expected[ident] = value
        assert list(basket.items()) == list(expected.items())
        assert probe.calls == ["list", *ids]
        trials += 1
print(json.dumps(dict(source=sha256(source.read_bytes()).hexdigest(), passed=trials, one_call_per_position=True)))
