"""v21 build, stage 1: B′, basket selection (plan sections 1.2 and 3; R1, R3, R4).

B1  One budget predicate. Under a per-item budget ("each") `proven_candidates` tested price x quantity, while
    `price_faults` tests the unit price. It now tests the unit price too (R1: no race text holds such a budget, so the
    plain reading is used and the two agree).
B2  A refused checkout is remembered. `Ending.checkout_refused` (new) records the basket the store refused and the
    ground its reply gives, read by words, because in the starved end path the note model is not called (R3's
    grounds): stock (a single-line basket's line is marked gone), a price rise or a lower budget (the refused total
    becomes a ceiling), a higher budget or a dropped requirement (nothing is excluded: the races accept the same
    basket at the second checkout). It is called wherever a checkout is refused: `finish`, `order_proven`, and the
    model's own checkout (`Loom.carry_out`).
B3  Joint selection keeps items distinct. `proven_basket` tries the held basket first (the held preference stays: each
    item's held line is looked up among all its proven candidates), then every combination of the five cheapest proven
    candidates of each item (and its held line), by total; a combination that uses one
    listing for two items is tried only if no distinct one fits and the request does not ask for different items
    (R4: no passing race order lets one listing serve two items). A refused basket, and under a price ground any
    basket at or above the refused total, is skipped.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v21-build/make_b.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

SRC = (S.FORK / 'agent_v20.py').read_text()


def unit_text(name):
    start, end = S.span(SRC, name)
    return '\n'.join(SRC.split('\n')[start - 1:end])


NEW_BASKET = """    def checkout_refused(self, reply) -> None:
        cart = {i: self.held_units(i) or 0 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        if not cart or not isinstance(reply, dict):
            return
        text = self.spoken(reply.get('observation'))
        total = sum(((self.price_of(i) or 0.0) * q for i, q in cart.items()))
        ground = 'other'
        if re.search('gone up|crept up|marked higher|dearer|more expensive|pricier|asks more money|costs different money|marked differently|(?:amount|money|price|sticker|dollar|cost|charge)\\\\b.{0,40}\\\\b(?:altered|not the same|moved|tweaked|changed|risen|rose|jumped|climbed|went up)', text, re.I):
            ground = 'price'
        elif re.search('none left|no more|sold out|out of stock|\\\\bgone\\\\b|bought the last|the last of|taken the final|zero left|run dry|nothing left|unavailable|unobtainable|disappeared|grabbed the lot|\\\\bbare\\\\b|vanished|snapped up|all out', text, re.I):
            ground = 'stock'
            if len(cart) == 1:
                self.gone[next(iter(cart))] = self.step
        elif re.search('good news|topped up|more room|refund|bonus|spend more|up to the amount', text, re.I):
            ground = 'budget up'
        elif re.search("no need to worry|let (?:it )?go|\\\\baside\\\\b|no longer|don'?t trouble|loosen|off the (?:list|checklist)|widen the net|further afield", text, re.I):
            ground = 'drop'
        elif re.search('limit|budget|spend|afford|price|cost|charge|\\\\bover\\\\b|\\\\d{2,}', text, re.I):
            ground = 'price'
        if ground == 'price':
            self.refused_total = min(self.refused_total, total)
        if ground in ('stock', 'price', 'other'):
            self.refused_orders.add(tuple(sorted(cart.items())))
        self.trace.append({'kind': 'checkout_refused', 'ground': ground, 'basket': cart, 'text': text[:160]})

    def proven_basket(self) -> dict[str, int] | None:
        each = self.brief.get('budget_scope') == 'each'
        capped = isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool))
        owned = self.line_items()
        width = 5 if len(self.items) <= 6 else 3
        full = [self.proven_candidates(number, 0.0) for number in range(1, len(self.items) + 1)]
        if not full or not all(full):
            return None
        apart = bool(re.search('\\\\b(?:different|another|other|separate|distinct)\\\\b', self.request or '', re.I))
        held = tuple((next((i for i in pool if owned.get(i) == number), pool[0]) for number, pool in enumerate(full, 1)))
        pools = [pool[:width] + ([h] if h not in pool[:width] else []) for pool, h in zip(full, held)]
        combos = sorted(itertools.product(*pools), key=lambda c: (sum(((self.price_of(i) or 0.0) * item.qty for i, item in zip(c, self.items))), c))
        for shared in (False, True):
            if shared and apart:
                break
            for combo in [held] + combos:
                if not shared and len(set(combo)) < len(combo):
                    continue
                picks: dict[str, int] = {}
                for i, item in zip(combo, self.items):
                    picks[i] = picks.get(i, 0) + item.qty
                spent = sum(((self.price_of(i) or 0.0) * q for i, q in picks.items()))
                if capped and (not each) and spent > self.budget + 1e-09:
                    continue
                if tuple(sorted(picks.items())) in self.refused_orders or spent >= self.refused_total - 1e-09:
                    continue
                return picks
        return None"""

STEPS = [
    ('edit', 'CartFill._state',
     """        self.refused_cart: dict[str, int] = {}
""",
     """        self.refused_cart: dict[str, int] = {}
        self.refused_orders: set[tuple] = set()
        self.refused_total = float('inf')
"""),
    ('edit', 'Ending.proven_candidates',
     """            if capped and (price * item.qty > self.budget + 1e-09 if each else others + price * item.qty > self.budget + 1e-09):""",
     """            if capped and (price > self.budget + 1e-09 if each else others + price * item.qty > self.budget + 1e-09):"""),
    ('edit', 'Ending.proven_basket', unit_text('Ending.proven_basket'), NEW_BASKET),
    ('edit', 'Ending.order_proven',
     """        reply = self.act(buy, args)
        if reply is not None:
            self.buys += 1
            self.observe(buy, reply.get('observation'))
        return self.finished""",
     """        reply = self.act(buy, args)
        if reply is not None:
            self.buys += 1
            self.observe(buy, reply.get('observation'))
            if not self.finished and (not reply.get('finished')):
                self.checkout_refused(reply)
        return self.finished"""),
    ('edit', 'Ending.finish',
     """                    self.refused_at = self.step
                    self.observe(buy, reply.get('observation'))
                    return 'the checkout was refused: ' + self.show(reply.get('observation'))""",
     """                    self.refused_at = self.step
                    self.observe(buy, reply.get('observation'))
                    if not self.finished and (not reply.get('finished')):
                        self.checkout_refused(reply)
                    return 'the checkout was refused: ' + self.show(reply.get('observation'))"""),
    ('edit', 'Ending.finish',
     """                if reply is not None:
                    self.buys += 1
                    self.observe(buy, reply.get('observation'))
                    if self.finished or self.left() <= 0:""",
     """                if reply is not None:
                    self.buys += 1
                    self.observe(buy, reply.get('observation'))
                    if not self.finished and (not reply.get('finished')):
                        self.checkout_refused(reply)
                    if self.finished or self.left() <= 0:"""),
    ('edit', 'Loom.carry_out',
     """                self.refused_cart = {i: self.held_units(i) or 0 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}""",
     """                self.refused_cart = {i: self.held_units(i) or 0 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
                self.checkout_refused(reply)"""),
]

if __name__ == '__main__':
    S.build('b', S.FORK / 'agent_v20.py', S.V20_SHA, STEPS,
            changed=['CartFill._state', 'Ending.proven_candidates', 'Ending.proven_basket', 'Ending.order_proven', 'Ending.finish', 'Loom.carry_out'],
            added=['Ending.checkout_refused'])
