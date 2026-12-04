"""Q02b: Q02 dash/no-punctuation cases, shopper answers 'Yes.' to the agent's 'Please confirm ...' question (no limit)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q02_refusal_need as Q2
for agent in AGENTS:
    for reply, quote in [c for c in Q2.CASES if c[0].startswith(('No -', 'No it', 'Hmm'))]:
        state = {'n': 0}
        def shopper(text, w, reply=reply, state=state):
            low = text.casefold()
            if low.startswith('may i buy'):
                state['n'] += 1
                return reply if state['n'] == 1 else 'Yes.'
            if low.startswith('please confirm'):
                return 'Yes.'
            if 'preference' in low:
                return 'No preference.'
            return Q2.DETAIL
        w = World(Q2.P, Q2.Q, shopper=shopper)
        c = contract(items=[item('1', 'widget')], budget=Q2.BUDGET, duties=[Q2.APPR])
        it = interpreter({reply: ('no', [Q2.steel(quote)]), Q2.DETAIL: ('unknown', [Q2.steel('It has to be stainless steel')]), 'Yes.': ('yes', []), 'No preference.': ('unknown', [])})
        r = run(agent, w, c, interpret=it, fake_clock=True)
        verdict = 'CORRECT' if w.purchases and w.purchases[0].get('product_id') == 'b' else 'WRONG' if w.purchases else 'no-finish'
        line(f'Q02b no-limit confirm=Yes {reply!r}', r, f'-> {verdict}')
