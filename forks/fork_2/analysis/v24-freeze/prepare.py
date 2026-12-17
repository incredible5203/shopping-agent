"""Reproduce the two shared source edits and preserve existing diagnostic counters."""
from pathlib import Path
import hashlib, sys
root = Path(sys.argv[1])
raw = (root / "start.py").read_bytes()
share = (root / "space/share.py").read_bytes()
locals_only = (root / "space/locals.py").read_bytes()
assert hashlib.sha256(raw).hexdigest() == "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
expr = b"{ident: qty for ident in self.cart_ids() if (qty := self.held_units(ident))}"
anchor = b"class CartLines:\n\n"
def held(data):
    assert data.count(expr) == 6
    return data.replace(expr, b"self.held_cart()").replace(anchor, anchor + b"    def held_cart(self):\n        return " + expr + b"\n\n")
assert held(raw) == share
data = held(locals_only)
(root / "retained.py").write_bytes(data)
