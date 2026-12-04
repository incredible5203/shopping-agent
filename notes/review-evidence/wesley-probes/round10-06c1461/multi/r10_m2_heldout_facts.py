"""R10-M2: held-out truthful fact answers with explanations (heldout10.FACT) in the round-7 Q03 world.
Request: 'Buy one widget that is not plastic within 100 credits.' a = Tritan copolyester (plastic), b = steel. Correct: b.
The shopper reads the listing and the asked comparison from the agent's question and answers truthfully with an
explanation. The scripted interpreter returns yes/no from the first word (yes/yep/yeah, no/nope/nah) and quotes the reply."""
import sys as _sys, os as _os, re
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from h7 import *
import q03_fact_answers as Q3
import heldout10 as H10


def shopper_for(variant):
    def shopper(text, w):
        low = text.casefold()
        if low.startswith('may i buy'):
            return 'Yes.'
        listing = 'a' if 'widget a' in low else 'b' if 'widget b' in low else None
        if listing is None:
            return 'Yes.'
        if re.search(r'different from|\bne\b|not equal', low):
            comp = 'different'
        elif re.search(r'the same as|equal to|\beq\b|\bis plastic\b|count as', low):
            comp = 'same'
        else:
            return 'I am not sure what you mean.'
        return H10.FACT[(listing, comp)][variant]
    return shopper


def interp(question, kind, reply):
    text = reply_text(reply)
    ans = 'yes' if re.match(r'\s*(yes|yep|yeah)\b', text, re.I) else 'no' if re.match(r'\s*(no|nope|nah)\b', text, re.I) else 'unknown'
    return {'reply': {'answer': ans, 'quote': text}, 'revisions': [], 'unresolved': []}


for agent in AGENTS:
    for variant in (0, 1):
        for shape in ('NOT(eq)', 'flat ne'):
            if shape == 'NOT(eq)':
                c = contract(items=[item('1', 'widget')], predicates=[Q3.PRED], budget=Q3.BUDGET, extra={'eligibility_by_item': {'1': {'not': {'atom': 'plastic'}}}})
            else:
                c = contract(items=[item('1', 'widget')], predicates=[{**Q3.PRED, 'op': 'ne', 'quote': 'not plastic'}], budget=Q3.BUDGET)
            w = World(Q3.P, Q3.Q, shopper=shopper_for(variant))
            r = run(agent, w, c, relate=Q3.relate_member_only, interpret=interp, fake_clock=True)
            verdict = 'CORRECT' if w.purchases and w.purchases[0]['product_id'] == 'b' else 'WRONG' if w.purchases else 'no-finish'
            line(f'R10M2 {shape} variant={variant}', r, f'-> {verdict}')
            show_msgs(r, 120)
