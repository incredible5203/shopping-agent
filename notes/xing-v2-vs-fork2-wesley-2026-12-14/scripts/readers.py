"""One more cart-write form for fork_2's role-free race reader, seen first in race 53 (world w-0ce5e4): a call whose
two arguments are a listing id and a whole number, answered with nothing but a true flag ({"worked": true}). It is
read as that line set to that count. Importing this module wraps g1_race_measures.cart_of in place, so every reader
that goes through that module (its own load, the v17 review's bodies.read) sees the extra form; the tools under
forks/fork_2/analysis are not edited.
"""
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import g1_race_measures as G  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
_base = G.cart_of


def cart_of(call):
    got = _base(call)
    if got is not None:
        return got
    args = call.get('args') or {}
    obs = call.get('observation')
    if not isinstance(args, dict) or len(args) != 2 or not isinstance(obs, dict) or len(obs) != 1:
        return None
    ids = [v for v in args.values() if isinstance(v, str) and PID.fullmatch(v)]
    counts = [v for v in args.values() if isinstance(v, int) and not isinstance(v, bool)]
    if len(ids) == 1 and len(counts) == 1 and next(iter(obs.values())) is True:
        return {'_update': (ids[0], counts[0])}
    return None


if getattr(G.cart_of, '__name__', '') != 'cart_of' or G.cart_of is _base:
    G.cart_of = cart_of
