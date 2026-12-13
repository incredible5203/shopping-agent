"""Apply V1c (the v17 plan): V1's completion in the decline-to-purchase conversion.

`ruled_out` has two key-absent clauses: a listing is ruled out when the shelf states a property and the listing names
no key for it (one in the negated-value branch, one in the general branch). V1c adds an argument, `absent=True`, which
keeps both clauses for every existing caller. `cart_sound` and `proven_picks` pass `absent=False`, so the clauses do
not apply there. A record that states another value, or an excluded value, still rules a listing out.

The script refuses any source but the DF stage; each target must occur exactly once.
Usage: python3 -I -B forks/fork_2/analysis/v17-build/make_v1c.py   (from the repository root, after make_df.py)
"""
import ast
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
DF = 'b059e58b23ea9b1d69d16d5cdf29b210539a82f2d8ed65ae5e1bbeff81d03a02'
EDITS = [
    ("    def ruled_out(self, ident: str, number: int, read: bool=False, loose: bool=False) -> str:\n",
     "    def ruled_out(self, ident: str, number: int, read: bool=False, loose: bool=False, absent: bool=True) -> str:\n"),
    ("                if prop and self.shelf_states(number, prop) and (not any((_names(_spelled(prop), _spelled(k)) for k in keys))):\n                    return need\n                continue\n",
     "                if absent and prop and self.shelf_states(number, prop) and (not any((_names(_spelled(prop), _spelled(k)) for k in keys))):\n                    return need\n                continue\n"),
    ("            if prop and self.shelf_states(number, prop) and (not any((_names(_spelled(prop), _spelled(k)) for k in keys))) and (not self.held_under_twin(ident, prop, value, number)):\n",
     "            if absent and prop and self.shelf_states(number, prop) and (not any((_names(_spelled(prop), _spelled(k)) for k in keys))) and (not self.held_under_twin(ident, prop, value, number)):\n"),
    ("            if not any((not self.ruled_out(i, number) for i in mine)):\n",
     "            if not any((not self.ruled_out(i, number, absent=False) for i in mine)):\n"),
    ("            pick = next((i for i in self.ranked_fits(number, picks) if self.states_needs(i, number) and (not self.ruled_out(i, number))), None)\n",
     "            pick = next((i for i in self.ranked_fits(number, picks) if self.states_needs(i, number) and (not self.ruled_out(i, number, absent=False))), None)\n"),
]


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != DF:
        raise SystemExit('the working source is not the DF stage')
    text = data.decode('utf-8')
    for old, new in EDITS:
        if text.count(old) != 1:
            raise SystemExit(f'target occurs {text.count(old)} times: {old.strip()[:80]!r}')
        text = text.replace(old, new)
    out = text.encode('utf-8')
    ast.parse(out)
    SOURCE.write_bytes(out)
    print(f'V1c applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
