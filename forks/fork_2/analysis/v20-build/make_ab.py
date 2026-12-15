"""v20 build, stage 1: A and B, one design (plan section 2).

A. The code's own checkout runs the buy path's code checks. `Ending.finish`, after `whole_cart`, for a held cart it
   is about to order, calls the new `Ending.end_repaired`: the buy path's own quantity repair
   (`fix_counts(count_fixes())`), then the new `Ending.end_faults` (sold-out lines, lines stating a value the shopper
   rules out, and the buy path's price and budget test, `price_faults`). With a fault left, the proven basket is tried
   first (`order_proven('finish')`); if it orders, `finish` ends there. Otherwise `finish` goes on as v19: A repairs and
   never declines.
B. A held line that makes the whole basket impossible is reconsidered. `Ending.proven_basket` makes its basket as v19
   does (held candidates first); when that fails, it tries once more with the cheapest proven candidate of each item.
   `Ending.rebuild_cart` (fork-only since v0: a rebuild from `ranked_fits`, which lets in unproven listings, after a
   refused code checkout; never run in the record) is removed with its call: after a refused checkout `finish` now
   reaches `order_proven('finish')`, B's proven basket.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-build/make_ab.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'Ending.finish',
     """        whole = self.whole_cart(holding)
        if self.finished or self.left() <= 0:
            return ''
        if whole and buy and (holding or""",
     """        whole = self.whole_cart(holding)
        if self.finished or self.left() <= 0:
            return ''
        if whole and buy and holding and self.end_repaired():
            return ''
        if whole and buy and (holding or"""),
    ('edit', 'Ending.finish',
     """                    self.observe(buy, reply.get('observation'))
                    if self.rebuild_cart() and (not self.finished) and (self.left() > 0):
                        last = self.act(buy, args)
                        self.trace.append({'kind': 'rebuilt_buy', 'reply': _clip(last, 200)})
                    if self.finished or self.left() <= 0:""",
     """                    self.observe(buy, reply.get('observation'))
                    if self.finished or self.left() <= 0:"""),
    ('remove', 'Ending.rebuild_cart'),
    ('edit', 'Ending.cart_holding',
     """    def cart_holding(self):""",
     """    def end_repaired(self) -> bool:
        wrong = self.count_fixes()
        fixed = self.fix_counts(wrong) if wrong else []
        if fixed:
            self.trace.append({'kind': 'end_counts_fixed', 'fixed': fixed})
        faults = self.end_faults()
        if not faults or self.finished:
            return self.finished
        self.trace.append({'kind': 'end_faults', 'faults': faults[:6]})
        return self.order_proven('finish') or self.finished

    def end_faults(self) -> list[str]:
        self.adopt_labels()
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not ids or not cat_key:
            return []
        known, label, owner = self.line_kinds(cat_key, ids)
        faults = [f'{i} is sold out' for i in ids if self.sold_out(i)]
        faults += [f'{i} states {prop} "{value}"' for i in ids for n in owner[i] for prop, value in self.forbidden_values(n) if self.states_value(i, prop, value)]
        return self.price_faults(known, ids, owner, faults)

    def cart_holding(self):"""),
    ('edit', 'Ending.proven_basket',
     """        each = self.brief.get('budget_scope') == 'each'
        picks: dict[str, int] = {}
        spent = 0.0
        owned = self.line_items()
        for number, item in enumerate(self.items, 1):
            pool = self.proven_candidates(number, 0.0 if each else spent)
            held = [i for i in pool if owned.get(i) == number]
            pick = (held or pool or [''])[0]
            if not pick:
                return None
            picks[pick] = picks.get(pick, 0) + item.qty
            spent += (self.price_of(pick) or 0.0) * item.qty
        if isinstance(self.budget, (int, float)) and (not each) and spent > self.budget + 1e-09:
            return None
        return picks""",
     """        each = self.brief.get('budget_scope') == 'each'
        owned = self.line_items()
        for held_first in (True, False):
            picks: dict[str, int] = {}
            spent = 0.0
            for number, item in enumerate(self.items, 1):
                pool = self.proven_candidates(number, 0.0 if each else spent)
                held = [i for i in pool if owned.get(i) == number] if held_first else []
                pick = (held or pool or [''])[0]
                if not pick:
                    break
                picks[pick] = picks.get(pick, 0) + item.qty
                spent += (self.price_of(pick) or 0.0) * item.qty
            else:
                if not (isinstance(self.budget, (int, float)) and (not each) and spent > self.budget + 1e-09):
                    return picks
        return None"""),
]

if __name__ == '__main__':
    S.build('ab', S.FORK / 'agent_v19.py', S.V19_SHA, STEPS,
            changed=['Ending.finish', 'Ending.proven_basket'],
            added=['Ending.end_faults', 'Ending.end_repaired'], removed=['Ending.rebuild_cart'])
