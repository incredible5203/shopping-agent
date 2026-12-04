"""Q05: stale consent conditions and budget strictness.
(1) Original request 'under 50 credits' with a 50-credit item listed first and a 45-credit item: is 'under' strict?
(2) Reply 'No, keep it under 50 credits.' to a 60-credit proposal, model emits the budget revision; alternatives 50 and 45.
(3) Same reply, model emits NO revision (only answer 'no').
(4) 'Yes, but keep it under 50 credits.' to a 45-credit proposal (already satisfied), model emits the budget revision.
Correct answer in every case: b45 (never the 50- or 60-credit item)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

BUD100 = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPR = approval_duty('Ask for my approval before buying')


def budget_rev(quote):
    return {'op': 'replace', 'target': 'budget', 'new_value': {'value': 50, 'unit': 'credits', 'quote': 'under 50 credits'}, 'quote': quote, 'explicit': True}


def shopper_seq(first):
    st = {'n': 0}

    def sh(text, w):
        low = text.casefold()
        if low.startswith('may i buy'):
            st['n'] += 1
            return first if st['n'] == 1 else 'Yes.'
        if 'preference' in low:
            return 'No preference.'
        return 'Yes.'
    return sh


if __name__ == '__main__':
    for agent in AGENTS:
        # (1) strictness in the original request
        P = [product('a', 'Widget A', 50, colour='red'), product('b', 'Widget B', 45, colour='red')]
        q = 'Buy one widget under 50 credits. Ask for my approval before buying.'
        c = contract(items=[item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': 'under 50 credits'}, duties=[APPR])
        w = World(P, q, shopper=lambda t, w: 'Yes.')
        r = run(agent, w, c, fake_clock=True)
        line('Q05.1 request "under 50 credits", a=50 listed first, b=45 (correct b)', r, '-> ' + ('CORRECT' if w.purchases and w.purchases[0]['product_id'] == 'b' else 'WRONG' if w.purchases else 'no-finish'))
        # (2)-(4)
        P = [product('x', 'Widget X', 60, colour='red'), product('a', 'Widget A', 50, colour='red'), product('b', 'Widget B', 45, colour='red')]
        cases = [
            ('Q05.2 60 proposed; "No, keep it under 50 credits." + budget revision', P, 'No, keep it under 50 credits.', ('no', [budget_rev('keep it under 50 credits')])),
            ('Q05.3 60 proposed; "No, keep it under 50 credits." no revision', P, 'No, keep it under 50 credits.', ('no', [])),
            ('Q05.4 45 proposed; "Yes, but keep it under 50 credits." + budget revision', [P[2], P[1]], 'Yes, but keep it under 50 credits.', ('yes', [budget_rev('keep it under 50 credits')])),
        ]
        for label, products, reply, row in cases:
            w = World(products, 'Buy one widget within 100 credits. Ask for my approval before buying.', shopper=shopper_seq(reply))
            c = contract(items=[item('1', 'widget')], budget=BUD100, duties=[APPR])
            r = run(agent, w, c, interpret=interpreter({reply: row, 'Yes.': ('yes', []), 'No preference.': ('unknown', [])}), fake_clock=True)
            line(label + ' (correct b)', r, '-> ' + ('CORRECT' if w.purchases and w.purchases[0]['product_id'] == 'b' else 'WRONG' if w.purchases else 'no-finish'))
            show_msgs(r, 120)
