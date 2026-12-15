"""v21 build, stage 6: G, the repair of the event bar B2's stop (an order over a limit the shopper stated).

The stop (build log, "The event cells"): in the six-goal event cells v21 ordered over a new limit the shopper had just
stated, twice, in the code's end path. The causes: (1) the end path did not read the figure a budget refusal states
(the note model is not called once the loop has starved), so its ceiling was the refused total; (2) "A never declines
the cart it found" ordered again a cart the shopper had refused with a stated limit, when no proven basket existed.

The user's decision (translated): "I approve the repair in v21. Go ahead." The repair:
G1  `checkout_refused` reads the figures of a budget refusal. A figure at or above the refused total is more room
    (nothing is excluded). A lower one, if at least a fifth of the total (so that a figure in another unit is not
    taken for the limit), is the shopper's stated limit (`stated_limit`), and the refused basket is excluded.
G2  `proven_basket` takes no basket over the stated limit.
G3  `price_faults` names a cart over the stated limit as a fault, on both paths; the buy path then holds the model's
    checkout with it.
G4  `finish` does not order a found cart over the stated limit: with no proven basket within it, it declines. This is
    the approved exception to "A never declines the cart it found", for this case only (`over_stated_limit`, new).
Fixtures E5-E7 (checks/v21_cases.py) were registered before this stage and fail on stage f (39 of 42).

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v21-build/make_g.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'Ending.checkout_refused',
     r"""        elif re.search('limit|budget|spend|afford|price|cost|charge|\\bover\\b|\\d{2,}', text, re.I):
            ground = 'price'
        if ground == 'price':
            self.refused_total = min(self.refused_total, total)
        if ground in ('stock', 'price', 'other'):""",
     r"""        elif re.search('limit|budget|spend|afford|price|cost|charge|\\bover\\b|\\d{2,}', text, re.I):
            ground = 'price'
            figures = [float(f.replace(',', '')) for f in re.findall('\\d[\\d,]*(?:\\.\\d+)?', text)]
            figures = [f for f in figures if f >= 10]
            if figures and max(figures) >= total - 1e-09:
                ground = 'budget up'
            elif figures and max(figures) >= 0.2 * total:
                ground = 'limit'
                self.stated_limit = min(getattr(self, 'stated_limit', None) or float('inf'), max(figures))
        if ground in ('price', 'limit'):
            self.refused_total = min(self.refused_total, total)
        if ground in ('stock', 'price', 'limit', 'other'):"""),
    ('edit', 'Ending.proven_basket',
     r"""                if tuple(sorted(picks.items())) in self.refused_orders or spent >= self.refused_total - 1e-09:
                    continue""",
     r"""                if tuple(sorted(picks.items())) in self.refused_orders or spent >= self.refused_total - 1e-09:
                    continue
                if getattr(self, 'stated_limit', None) is not None and spent > self.stated_limit + 1e-09:
                    continue"""),
    ('edit', 'CartFit.price_faults',
     r"""                if self.budget + 1e-09 < total <= 10 * self.budget:
                    faults.append(f'the total is {total:g}, over the budget of {self.budget:g}')
        return faults""",
     r"""                if self.budget + 1e-09 < total <= 10 * self.budget:
                    faults.append(f'the total is {total:g}, over the budget of {self.budget:g}')
        limit = getattr(self, 'stated_limit', None)
        if limit is not None and all((p is not None for p in prices.values())):
            total = sum((prices[i] * (self.held_units(i) or 0) for i in ids))
            if total > limit + 1e-09:
                faults.append(f'the total is {total:g}, over the new limit of {limit:g} the shopper stated')
        return faults"""),
    ('edit', 'Ending.finish',
     r"""                self.trace.append({'kind': 'end_cart_changed', 'broken': broken})
                if broken:
                    return self.decline_now(refuse)
""",
     r"""                self.trace.append({'kind': 'end_cart_changed', 'broken': broken})
                if broken:
                    return self.decline_now(refuse)
            if self.over_stated_limit():
                self.trace.append({'kind': 'stated_limit_holds', 'limit': self.stated_limit})
                return self.decline_now(refuse)
"""),
    ('edit', 'Ending.basket_refused',
     r"""    def basket_refused(self) -> bool:""",
     r"""    def over_stated_limit(self) -> bool:
        limit = getattr(self, 'stated_limit', None)
        if limit is None:
            return False
        total = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in self.cart_ids()))
        return total > limit + 1e-09

    def basket_refused(self) -> bool:"""),
]

if __name__ == '__main__':
    S.build('g', S.STAGES / 'agent_v21_f.py', S.recorded('f'), STEPS,
            changed=['Ending.checkout_refused', 'Ending.proven_basket', 'CartFit.price_faults', 'Ending.finish'],
            added=['Ending.over_stated_limit'], final=True)
