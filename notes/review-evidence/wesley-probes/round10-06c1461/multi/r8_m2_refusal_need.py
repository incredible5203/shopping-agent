"""R8-M2 (variant of round-7 Q02 with consistent wording: the listing, the model value and every shopper sentence say
"steel"; confirmation questions get "Yes."). Original docstring follows.
Q02: a refusal that reveals a hidden hard need ('No - it needs to be stainless steel.'), the P21 case that bought the
correct item before the repair. The ideal model returns answer 'no' plus a typed add-predicate revision whose quote is
the need clause. Varies punctuation between the refusal word and the need, and the question limit. When the agent asks
a follow-up detail question the shopper answers 'It has to be stainless steel.' (the model again returns the typed
revision for that sentence). Correct purchase: b (steel)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPR = approval_duty('Ask for my approval before buying')
P = [product('a', 'Widget A', 30, material='plastic'), product('b', 'Widget B', 40, material='steel')]
DETAIL = 'It has to be steel.'


def steel(quote):
    return {'op': 'add', 'target': 'predicate:material', 'new_value': {'item': '1', 'field': 'material', 'op': 'eq', 'value': 'steel', 'unit': '', 'hard': True},
            'quote': quote, 'explicit': True}


CASES = [
    ('No - it needs to be steel.', 'it needs to be steel'),
    ('No, it needs to be steel.', 'it needs to be steel'),
    ('No. It needs to be steel.', 'It needs to be steel'),
    ('No it has to be steel.', 'it has to be steel'),
    ('Actually no, I need a steel one.', 'I need a steel one'),
    ('Not that one, I need steel.', 'I need steel'),
    ('Hmm, no plastic please - steel only.', 'steel only'),
    ('I need it in steel, not plastic.', 'I need it in steel'),
]
if __name__ == "__main__":
  for agent in AGENTS:
      for limit in (None, 3):
          for reply, quote in CASES:
              state = {'n': 0}

              def shopper(text, w, reply=reply, state=state):
                  low = text.casefold()
                  if low.startswith('may i buy'):
                      state['n'] += 1
                      return reply if state['n'] == 1 else 'Yes.'
                  if 'preference' in low:
                      return 'No preference.'
                  if 'confirm' in low:
                      return 'Yes.'
                  return DETAIL
              q = Q + (' Total of 3 messages from your side, no more.' if limit else '')
              w = World(P, q, shopper=shopper)
              c = contract(items=[item('1', 'widget')], budget=BUDGET, duties=[APPR],
                           question_limit={'value': 3, 'quote': 'Total of 3 messages from your side, no more'} if limit else None)
              it = interpreter({reply: ('no', [steel(quote)]), DETAIL: ('unknown', [steel('It has to be steel')]), 'Yes.': ('yes', []), 'No preference.': ('unknown', [])})
              r = run(agent, w, c, interpret=it, fake_clock=True)
              verdict = 'CORRECT' if w.purchases and w.purchases[0].get('product_id') == 'b' else 'WRONG' if w.purchases else 'no-finish'
              line(f'Q02 limit={limit} {reply!r}', r, f'-> {verdict}')
              if verdict != 'CORRECT':
                  show_msgs(r, 150)
