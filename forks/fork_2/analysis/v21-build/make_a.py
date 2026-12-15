"""v21 build, stage 2: A′, the code's own checkout (plan sections 1.1 and 3; the approved principle "A never declines
the cart it found, and never orders a cart it broke").

A1  (a) `cart_basket` sends its additions before its removals, so a refused addition leaves the cart as it was;
    (b) `finish` takes the cart's state again after any repair, and (c) does not order a cart the repair changed and left
    incomplete, or with a fault the cart it found did not have (`end_known` holds the found cart's faults): it declines
    instead. A fault the found cart already had does not count: A did not break it, and the cart is ordered as before
    (first build: the race replay's stop, race 49 `Mel` 1 and race 52 `Vanguard` 1, where a quantity fix was followed
    by a decline on a label fault the found cart had).
A2  `end_repaired` tests the planned cart before a quantity fix (`planned_fits`): a fix that would take the cart over
    the total budget is skipped.
A3  `run_count_calls` returns only the writes the store accepted; a refused one is traced apart.
A4  The fix's reserve is what remains to do (`end_keep`: the checkout, plus the approval steps when an order-stage
    step is due), passed to `fix_counts` by the end path only; the buy path keeps its reserve.
A5  `end_repaired` uses the buy path's `line_faults(False)`, as the v20 plan named; `Ending.end_faults` goes.
B2  (with stage 1) a basket the store refused is not ordered again while another proven basket exists
    (`basket_refused`); with none, the cart found is ordered as before.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v21-build/make_a.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

SRC = (S.STAGES / 'agent_v21_b.py').read_text()


def unit_text(name):
    start, end = S.span(SRC, name)
    return '\n'.join(SRC.split('\n')[start - 1:end])


STEPS = [
    ('edit', 'Ending.finish',
     """        if whole and buy and holding and self.end_repaired():
            return ''
""",
     """        if whole and buy and holding:
            before = self.cart_mark()
            if self.end_repaired() or self.finished or self.left() <= 0:
                return ''
            if self.cart_mark() == before and self.basket_refused() and self.order_proven('finish'):
                return ''
            if self.finished or self.left() <= 0:
                return ''
            if self.cart_mark() != before:
                fresh, holding = self.cart_holding()
                whole = self.whole_cart(holding)
                known = getattr(self, 'end_known', set())
                broken = not (whole and holding) or any((f not in known for f in self.line_faults(False)))
                self.trace.append({'kind': 'end_cart_changed', 'broken': broken})
                if broken:
                    return self.decline_now(refuse)
"""),
    ('edit', 'Ending.end_repaired', unit_text('Ending.end_repaired'),
     """    def end_repaired(self) -> bool:
        self.end_known = set(self.line_faults(False))
        wrong = [w for w in self.count_fixes() if self.planned_fits(*w)]
        fixed = self.fix_counts(wrong, self.end_keep()) if wrong else []
        if fixed:
            self.trace.append({'kind': 'end_counts_fixed', 'fixed': fixed})
        faults = self.line_faults(False)
        if not faults or self.finished:
            return self.finished
        self.trace.append({'kind': 'end_faults', 'faults': faults[:6]})
        return self.order_proven('finish') or self.finished

    def planned_fits(self, ident: str, have: int, want: int) -> bool:
        if not isinstance(self.budget, (int, float)) or isinstance(self.budget, bool) or self.brief.get('budget_scope') == 'each':
            return True
        prices = {i: self.price_of(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        if any((p is None for p in prices.values())):
            return True
        total = sum((prices[i] * (want if i == ident else self.held_units(i) or 0) for i in prices))
        if total <= self.budget + 1e-09:
            return True
        self.trace.append({'kind': 'end_count_skipped', 'line': ident, 'want': want, 'total': total})
        return False

    def end_keep(self) -> int:
        return 1 + (self.limits.gate_steps - 1 if any((p['when'] == 'order' for p in self.process)) else 0)

    def basket_refused(self) -> bool:
        held = {i: self.held_units(i) or 0 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        return bool(held) and tuple(sorted(held.items())) in self.refused_orders"""),
    ('remove', 'Ending.end_faults'),
    ('edit', 'Ending.cart_basket',
     """        calls = self.cart_calls(picks, drop) if cart else None
""",
     """        calls = self.cart_calls(picks, drop) if cart else None
        if calls and drop:
            calls = sorted(calls, key=lambda args: any((d in _dump(args) for d in drop)))
"""),
    ('edit', 'CartLines.fix_counts',
     """    def fix_counts(self, wrong: list[tuple[str, int, int]]) -> list[str]:""",
     """    def fix_counts(self, wrong: list[tuple[str, int, int]], keep: int | None=None) -> list[str]:"""),
    ('edit', 'CartLines.fix_counts',
     """        if len(calls) + self.limits.fix_calls_keep > self.left():""",
     """        if len(calls) + (self.limits.fix_calls_keep if keep is None else keep) > self.left():"""),
    ('edit', 'CartLines.run_count_calls',
     """            done.append(_dump(args) + ' -> ' + self.show(reply.get('observation'))[:300])""",
     """            seen = reply.get('observation')
            if _cart_refused(seen) or (isinstance(seen, dict) and 'refusal' in seen):
                self.trace.append({'kind': 'count_fix_refused', 'call': _dump(args)[:120]})
                continue
            done.append(_dump(args) + ' -> ' + self.show(seen)[:300])"""),
]

if __name__ == '__main__':
    S.build('a', S.STAGES / 'agent_v21_b.py', S.recorded('b'), STEPS,
            changed=['Ending.finish', 'Ending.end_repaired', 'Ending.cart_basket', 'CartLines.fix_counts', 'CartLines.run_count_calls'],
            added=['Ending.planned_fits', 'Ending.end_keep', 'Ending.basket_refused'], removed=['Ending.end_faults'])
