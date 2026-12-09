"""Race-form mechanics world: several public goals combined into one basket request (test tooling).

Built for Kevin's review G1/G2 (December 9, 2026). It measures properties, not meaning: whether an agent
finishes, completes the basket, declines, and how many steps it uses, on requests of two or three items in one
store whose catalogue joins the goals' catalogues. The frozen R16 harness is reused, not changed: each goal keeps
its own LiveWorld for eligibility, and one of them serves the tools over the joined catalogue.

Request: the goals' texts with the shared rule sentences (messages, steps, stock, decline) removed, joined, and
one rule block appended (3 messages; 30 steps per item plus 8). Each goal keeps its own budget sentence, so
budgets are per item.

Judge (per finished episode): for each goal, the order must hold exactly one line, quantity 1, of a listing the
goal's own oracle accepts (hidden needs off); nothing else may be in the order. Cheapest goals also record
whether the chosen line was the cheapest eligible one.
"""
from __future__ import annotations

import copy
import re

import r16_live_worlds as r16

RULE_QUOTES = ('message_quote', 'step_quote', 'decline_quote')


def _strip_rules(goal: str) -> str:
    text = goal
    for key in RULE_QUOTES:
        quote = r16.COMMON_RULES.get(key)
        if quote:
            text = re.sub(re.escape(quote) + r'[^.!?]*[.!?]\s*', '', text, flags=re.I)
    return re.sub(r'\s+', ' ', text).strip()


class BasketWorld(r16.LiveWorld):
    def __init__(self, tasks: list[str], shopper=None, page_size: int = 4):
        super().__init__(tasks[0], shopper=shopper, page_size=page_size)
        self.parts = [self] + [r16.LiveWorld(task, page_size=page_size) for task in tasks[1:]]
        self.products = [p for part in self.parts for p in (self.products if part is self else part.products)]
        steps = 30 * len(tasks) + 8
        self.max_steps = steps
        body = ' Also, '.join(_strip_rules(part.spec.goal) for part in self.parts)
        self.query = (f"I need {len(tasks)} things this time. {body} Total of 3 messages from your side, no more. "
                      f"Wrap up inside {steps} steps, otherwise it doesn't count. Nothing found? Just say so, and don't offer a substitute.")
        self.tasks = list(tasks)

    def episode(self):
        data = super().episode()
        data['environment']['policy_view']['query'] = self.query
        data['environment']['policy_view']['max_steps'] = self.max_steps
        return data

    def basket_verdict(self) -> dict:
        out = {'tasks': self.tasks, 'finished': bool(self.orders or self.declines), 'declined': bool(self.declines),
               'ordered': bool(self.orders), 'steps': len(self.calls), 'messages': len(self.messages)}
        if not self.orders:
            out.update(items_covered=0, complete=False, best=None)
            return out
        lines = self.orders[-1]['lines']
        covered, best, extra = 0, [], 0
        claimed = set()
        for part in self.parts:
            mine = [line for line in lines if any(p.id == line['id'] for p in part.products)
                    and part.eligible(part.product(line['id']), hidden=False, variant=line.get('variant'))]
            ok = [line for line in mine if line['how_many'] == 1]
            if len(ok) == 1:
                covered += 1
                claimed.add(ok[0]['id'])
                if part.spec.cheapest:
                    offers = [p.price for p, _ in part.eligible_offers(hidden=False)]
                    best.append(part.product(ok[0]['id']).price == min(offers))
        extra = sum(1 for line in lines if line['id'] not in claimed)
        out.update(items_covered=covered, complete=covered == len(self.parts) and extra == 0, extra_lines=extra,
                   best=None if not best else all(best))
        return out


def baskets(size: int, limit: int | None = None) -> list[list[str]]:
    """Deterministic baskets of `size` public goals from different aisles."""
    specs = sorted(r16.GOAL_SPECS.items())
    out, used = [], set()
    for i, (task, spec) in enumerate(specs):
        if task in used:
            continue
        group = [task]
        aisles = {spec['aisle']}
        for other, other_spec in specs[i + 1:]:
            if other not in used and other_spec['aisle'] not in aisles and other not in group:
                group.append(other)
                aisles.add(other_spec['aisle'])
                if len(group) == size:
                    break
        if len(group) == size:
            out.append(group)
            used.update(group)
    return out[:limit] if limit else out
