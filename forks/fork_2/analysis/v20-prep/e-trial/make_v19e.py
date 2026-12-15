"""A trial arm for the v20 plan's change E: v19 with a positive contradiction tested at the code's own checkout.

Never submitted: it exists to be replayed (README.md beside this file). Built from forks/fork_2/agent_v19.py:
- `Ending.contradicted` (new): the held cart lines whose record rules them out for their item by `ruled_out(...,
  absent=False)`, the form V1c gave `cart_sound` (a record that states another value or an excluded value; a missing
  key does not count). Unread listings and price limits are left out: a price limit is change A's.
- `Ending.finish`: after `whole_cart`, when such a line is held, the code checkout tries `order_proven('finish')`
  first (a basket of proven candidates). If it orders, `finish` ends there; otherwise it goes on as v19.
The trace gets one entry of kind `contradicted_lines` when such lines are found.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-prep/e-trial/make_v19e.py
"""
import ast
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
V19 = ROOT / 'forks/fork_2/agent_v19.py'
OUT = Path(__file__).resolve().parent / 'v19e.py'
V19_SHA = '23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c'

OLD_FINISH = """        fresh, holding = self.cart_holding()
        whole = self.whole_cart(holding)
        if self.finished or self.left() <= 0:
            return ''
        if whole and buy and"""
NEW_FINISH = """        fresh, holding = self.cart_holding()
        whole = self.whole_cart(holding)
        if self.finished or self.left() <= 0:
            return ''
        if holding and self.contradicted() and self.order_proven('finish'):
            return ''
        if whole and buy and"""
OLD_ANCHOR = """    def cart_holding(self):"""
NEW_HELPER = """    def contradicted(self) -> list[str]:
        owned = self.line_items()
        out = []
        for ident in self.cart_ids():
            number = owned.get(ident)
            if not number or (self.held_units(ident) or 0) <= 0 or ident not in self.full:
                continue
            why = self.ruled_out(ident, number, absent=False)
            if why and self.price_limit(why) is None:
                out.append(ident)
        if out:
            self.trace.append({'kind': 'contradicted_lines', 'lines': out})
        return out

    def cart_holding(self):"""


def main():
    raw = V19.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V19_SHA, 'agent_v19.py is not v19'
    text = raw.decode('utf-8')
    for old, new in ((OLD_FINISH, NEW_FINISH), (OLD_ANCHOR, NEW_HELPER)):
        assert text.count(old) == 1, old[:60]
        text = text.replace(old, new)
    compile(text, 'v19e', 'exec')
    tree = ast.parse(text)
    names = {f'{n.name}.{f.name}' for n in tree.body if isinstance(n, ast.ClassDef) for f in n.body if isinstance(f, ast.FunctionDef)}
    assert 'Ending.contradicted' in names and 'Ending.finish' in names
    OUT.write_text(text)
    print(f'written {OUT.relative_to(ROOT)}: {len(text.encode())} bytes, SHA-256 {hashlib.sha256(text.encode()).hexdigest()}')


if __name__ == '__main__':
    main()
