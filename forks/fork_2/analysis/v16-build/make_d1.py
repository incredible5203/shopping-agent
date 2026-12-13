"""Apply D1-out (the v16 plan) to the working source: `pick_swap`'s executed checkout-time swap returns to the source.

The source has no `pick_swap`. It leaves the cheapest-pick rule to the ledger and the model. v16 does the same:
- the checkout path calls `silent_hold()` alone, where it called `pick_swap() or silent_hold()`;
- `pick_swap` is removed;
- its `pick_swaps` state, which nothing else reads, is removed.

`proven_candidates`, `others_cost` and `swap_line` stay: `silent_hold` and `proven_basket` use them.

The script refuses any source but v15, and each target must occur exactly once.

Usage: python3 -I -B forks/fork_2/analysis/v16-build/make_d1.py   (from the repository root)
"""
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
V15 = '55c7c4ab8246c1f17c9c629f19bdb9969ce939ed4231e76e106c2935ee3f186f'


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != V15:
        raise SystemExit('the working source is not v15')
    text = data.decode('utf-8')
    for old, new in (("        picked = self.pick_swap() or self.silent_hold()\n", "        picked = self.silent_hold()\n"),
                     ("        self.pick_swaps: set[tuple[str, str]] = set()\n", "")):
        if text.count(old) != 1:
            raise SystemExit(f'target occurs {text.count(old)} times: {old.strip()!r}')
        text = text.replace(old, new)
    if text.count('    def pick_swap(self)') != 1:
        raise SystemExit('pick_swap not found once')
    start = text.index('    def pick_swap(self)')
    while True:   # the decorator lines directly above go with the function
        prev = text.rindex('\n', 0, start - 1) + 1
        if text[prev:start].startswith('    @'):
            start = prev
        else:
            break
    end = text.index('\n    def ', text.index('    def pick_swap(self)') + 1) + 1
    while text[text.rindex('\n', 0, end - 1) + 1:end].startswith('    @'):   # the next function's decorators stay
        end = text.rindex('\n', 0, end - 1) + 1
    text = text[:start] + text[end:]
    for gone in ('pick_swap', 'pick_swaps'):
        if gone in text:
            raise SystemExit(f'{gone} still referenced')
    out = text.encode('utf-8')
    SOURCE.write_bytes(out)
    print(f'D1-out applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
