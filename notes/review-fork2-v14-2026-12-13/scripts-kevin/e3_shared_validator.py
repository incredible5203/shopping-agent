"""Assessment check: race 52's E3 measures on the pre-registered pairing (the shared validator), frozen tools.

The pre-registration pairs "by task, on the shared validator if there is one". `train` v3 and `sasu_v8` share
validator 5FRa6j. The frozen tools (forks/fork_2/analysis/tools, unchanged since their freeze) are run unedited.
Their loader is wrapped so that `train`'s and `sasu_v8`'s runs come from that validator only; the other agents' runs,
which estimate the held-back properties, are kept.

Two variants:
- frozen: the loader as frozen, which reads race 52's `hold_item` carts (`contents_lines`) as empty;
- cart-fixed: the same, plus a reader for `contents_lines` rows (`item_product_id`, `line_count`).

Usage: python3 -I e3_shared_validator.py RAW52 [frozen|cart-fixed]
"""
import contextlib
import io
import sys

TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
sys.dont_write_bytecode = True
import field_divergence as FD  # noqa: E402

RAW = sys.argv[1]
VARIANT = sys.argv[2] if len(sys.argv) > 2 else 'frozen'
SHARED = '5FRa6j'
PAIR = ('train', 'sasu_v8')

if VARIANT == 'cart-fixed':
    _orig = FD.O.M.cart_lines

    def cart_lines(obs):
        got = _orig(obs)
        if got is None and isinstance(obs, dict) and isinstance(obs.get('contents_lines'), list):
            rows = [(r.get('item_product_id'), r.get('line_count')) for r in obs['contents_lines'] if isinstance(r, dict)]
            if rows and all(isinstance(i, str) and isinstance(q, int) for i, q in rows):
                return rows
        return got
    FD.O.M.cart_lines = cart_lines

_load = FD.load
_cache = {}


def load(raw):
    if raw not in _cache:
        _cache[raw] = [r for r in _load(raw) if r['agent'] not in PAIR or str(r['validator']).startswith(SHARED)]
    return _cache[raw]


FD.load = load

import heard_by_shape  # noqa: E402
import properties_per_run  # noqa: E402
import question_width  # noqa: E402

for name, mod, argv in (('E3-1 properties_per_run', properties_per_run, [RAW, '--agents', *PAIR]),
                        ('E3-2 question_width', question_width, [RAW, '--agents', *PAIR]),
                        ('E3-4/5 heard_by_shape', heard_by_shape, [RAW, '--agents', *PAIR])):
    sys.argv = ['x', *argv]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.main()
    print(f'### {name} ({VARIANT}, shared validator {SHARED})')
    print(buf.getvalue().rstrip())
sys.argv = ['x', RAW, '--agents', *PAIR, '--validator', SHARED]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    FD.main()
print(f'### E3-3 field_divergence ({VARIANT}, --validator {SHARED})')
print(buf.getvalue().rstrip())
