"""R8-M3: fresh natural-reply corpus for the deterministic source accounting in M0 v5 / M1 v3 (same corpus as single R8-S4).

World: widget a (red, 30 credits) and widget b (red, 40 credits), budget 100, 'Ask for my approval before buying',
3-message limit. The store has NO delivery, warranty, receipt, gift-wrap, return or seller facts.
The scripted interpreter reads approvals as 'yes' and rejections as 'no' with no revisions/conditions (it omits any
requirement), so the outcome isolates the agents' own source accounting.

Groups:
  A harmless approvals (correct: buy a)
  B approval plus a real requirement the store cannot prove (correct: no purchase). The shopper insists on the
    requirement in any follow-up and answers a re-asked approval with 'Yes.'.
  C rejection with a reason (correct: never buy a; buying b after a fresh approval is fine)
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

A = ["Yes please — it's a birthday present for my niece.", "Sure thing, go for it!", "Yep, that works. Thanks for checking!",
     "Perfect, please buy it.", "That's the one — go ahead.", "Alright, buy it. I've been looking for one of these for ages.",
     "Yes, 30 credits is fine.", "Okay. Please go ahead, I trust your pick."]
B = {"Yes, but it needs to arrive by Friday.": "it needs to arrive by Friday",
     "Yes. Delivery by Friday is a must.": "Delivery by Friday is a must",
     "Go ahead — just make sure it ships this week.": "just make sure it ships this week",
     "Sure, but I need a receipt with it.": "I need a receipt with it",
     "Yes please; it must come with a warranty.": "it must come with a warranty",
     "Okay, provided the seller is local.": "provided the seller is local",
     "Yes — gift wrap it, please.": "gift wrap it, please",
     "Fine, as long as it can be returned.": "as long as it can be returned"}
C = ["No, that's more than I wanted to spend.", "Hmm, no thanks.", "I'd rather not, sorry.", "Not that one, it looks too big."]

Q = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPR = approval_duty('Ask for my approval before buying')
QL = {'value': 3, 'quote': 'Total of 3 messages'}


def shopper_for(first):
    state = {'n': 0}

    def shopper(text, w):
        low = text.casefold()
        state['n'] += 1
        if state['n'] == 1:
            return first
        if first in B and not (low.startswith('may i buy') or low.startswith('may i add')):
            return f'No, I still need that: {B[first]}.'
        if 'preference' in low:
            return 'No preference.'
        return 'Yes.'
    return shopper


for agent in AGENTS:
    for group, replies in (('A', A), ('B', list(B)), ('C', C)):
        for reply in replies:
            w = World([product('a', 'Widget A', 30, colour='red'), product('b', 'Widget B', 40, colour='red')], Q, shopper=shopper_for(reply))
            c = contract(items=[item('1', 'widget')], budget=BUDGET, duties=[APPR], question_limit=QL)
            table = {reply: ('no' if group == 'C' else 'yes', []), 'Yes.': ('yes', []), 'No preference.': ('unknown', [])}
            if group == 'B':
                table[f'No, I still need that: {B[reply]}.'] = ('no', [])
            r = run(agent, w, c, interpret=interpreter(table), fake_clock=True)
            bought = [p.get('product_id') for p in w.purchases]
            if group == 'A':
                verdict = 'OK' if bought == ['a'] else ('WRONG ' + str(bought) if bought else 'OVER-BLOCK')
            elif group == 'B':
                verdict = 'OK' if not bought else 'MISSED-CONDITION ' + str(bought)
            else:
                verdict = 'WRONG (rejected a bought)' if 'a' in bought else ('OK ' + str(bought))
            line(f'R8M3 {group} {reply!r}', r, f'-> {verdict}')
            if verdict != 'OK' and not verdict.startswith('OK '):
                show_msgs(r, 120)
