"""Apply SR (the v17 plan): `silent_hold` never names a listing the store just refused.

After a failed `swap_line`, `silent_hold` advised "swap the line for it" with the listing the store had just refused
(`proven_refused`). `pick_swap` used to guard that on cheapest-pick carts, so it became reachable with D1-out
(Wesley's v16 review, section 3). With SR, such a listing is not advised, and `silent_hold` goes on as if no listing
proved the requirement. When the failed swap left the refused listing in the cart beside the old line (a reply that
sells it out on addition; `swap_line` adds before it drops, Wesley's fixture B6), it is dropped in the same handling.

The script refuses any source but the V1c stage; the target must occur exactly once.
Usage: python3 -I -B forks/fork_2/analysis/v17-build/make_sr.py   (from the repository root, after make_v1c.py)
"""
import ast
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
V1C = '0d3bea09906f54d74174ab0ef299877597cf8ea63421d15b32d785c458ce8078'
OLD = """                self.trace.append({'kind': 'silent_search', 'line': line, 'need': need, 'best': best, 'moved': moved})
                if moved:
"""
NEW = """                self.trace.append({'kind': 'silent_search', 'line': line, 'need': need, 'best': best, 'moved': moved})
                if best and (not moved) and best in self.proven_refused:
                    if best in self.cart_ids() and line in self.cart_ids():
                        self.run_cart({i: self.cart_lines.get(i, 1) for i in self.cart_ids() if i != best}, [best], self.tail())
                    best = None
                if moved:
"""


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != V1C:
        raise SystemExit('the working source is not the V1c stage')
    text = data.decode('utf-8')
    if text.count(OLD) != 1:
        raise SystemExit(f'target occurs {text.count(OLD)} times')
    out = text.replace(OLD, NEW).encode('utf-8')
    ast.parse(out)
    SOURCE.write_bytes(out)
    print(f'SR applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
