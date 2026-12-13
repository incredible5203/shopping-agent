"""Apply DF (the v17 plan): the decline fill returned to the source.

The fork's fills take `ranked_fits` (proven listings, then unproven ones that no record contradicts) and, with `read`,
`unruled`. The source's take `stated_fit` only. DF returns these to the source's text, read from
`control/agent_v8.py` (text only, never executed):
- `fill_short_cart`, `fill_empty_cart`, `cart_stated_fits` and `cart_holding`;
- `fill_at_decline`'s message.

It also removes:
- the `read` argument from `whole_cart` and from `finish`'s two calls;
- `first_affordable` and `unruled`, which lose every caller.

Both the decline path and `finish` use these fills, so DF changes both, as the source has them.

The script refuses any source but v16; each target must occur exactly once.
Usage: python3 -I -B forks/fork_2/analysis/v17-build/make_df.py   (from the repository root)
"""
import ast
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
CONTROL = Path('forks/fork_2/control/agent_v8.py')
V16 = '18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888'


def method_text(text, name):
    """The full text of a method (with its decorators), by AST line numbers."""
    tree = ast.parse(text)
    found = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(found) != 1:
        raise SystemExit(f'{name}: {len(found)} definitions')
    n = found[0]
    lines = text.split('\n')
    start = min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1
    return '\n'.join(lines[start:n.end_lineno]) + '\n'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f'target occurs {text.count(old)} times: {old[:80]!r}')
    return text.replace(old, new)


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != V16:
        raise SystemExit('the working source is not v16')
    text = data.decode('utf-8')
    control = CONTROL.read_text()
    for name in ('fill_short_cart', 'fill_empty_cart', 'cart_stated_fits', 'cart_holding'):
        text = replace_once(text, method_text(text, name), method_text(control, name))
    for name in ('first_affordable', 'unruled'):
        text = replace_once(text, method_text(text, name) + '\n', '')
    text = replace_once(text, "    def whole_cart(self, holding, read: bool=False):\n", "    def whole_cart(self, holding):\n")
    text = replace_once(text, "            whole = self.fill_short_cart(read) or not self.can_refuse()\n",
                        "            whole = self.fill_short_cart() or not self.can_refuse()\n")
    text = replace_once(text, "        fresh, holding = self.cart_holding(True)\n        whole = self.whole_cart(holding, True)\n",
                        "        fresh, holding = self.cart_holding()\n        whole = self.whole_cart(holding)\n")
    old_why = "        why = 'Every requested item has an opened listing that no record contradicts' if low or shut else f'No category was read to its end ({said})'\n"
    new_why = "        why = 'A listing that Aura opened states every requirement' if low or shut else f'No category was read to its end ({said})'\n"
    text = replace_once(text, old_why, new_why)
    text = replace_once(text, "The cart holds, for each item, the opened listing with the best evidence: one whose record states every requirement, else one that no record contradicts. Cart now:",
                        "Aura put in the cart, for each item, the cheapest opened listing whose record states every requirement. Cart now:")
    for gone in ('first_affordable', 'unruled(', 'cart_holding(True)', 'fill_short_cart(read)', 'fill_empty_cart(read)'):
        if gone in text:
            raise SystemExit(f'{gone} still referenced')
    out = text.encode('utf-8')
    ast.parse(out)
    SOURCE.write_bytes(out)
    print(f'DF applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
