"""Q11: typed decoding of model outputs. The scripted model answers the purchase-approval interpretation (shopper said
'Yes.') with a malformed but JSON-valid object; relate/compile variants too. Checks: no exception escapes run_episode,
the run terminates, and no purchase happens on an output that does not validly say yes (a bounded retry with a valid
second answer may buy)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

APPR = approval_duty('Ask for my approval before buying')
Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
BUD = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
GOOD = {'reply': {'answer': 'yes', 'quote': 'Yes.'}, 'revisions': [], 'unresolved': []}
BAD_INTERPRET = {
    'answer bool True': {'reply': {'answer': True, 'quote': 'Yes.'}, 'revisions': [], 'unresolved': []},
    'answer YES upper': {'reply': {'answer': 'YES', 'quote': 'Yes.'}, 'revisions': [], 'unresolved': []},
    'reply is a string': {'reply': 'yes', 'revisions': [], 'unresolved': []},
    'revisions dict': {'reply': {'answer': 'yes', 'quote': 'Yes.'}, 'revisions': {}, 'unresolved': []},
    'revisions [None]': {'reply': {'answer': 'yes', 'quote': 'Yes.'}, 'revisions': [None], 'unresolved': []},
    'unresolved string': {'reply': {'answer': 'yes', 'quote': 'Yes.'}, 'revisions': [], 'unresolved': 'x'},
    'quote None': {'reply': {'answer': 'yes', 'quote': None}, 'revisions': [], 'unresolved': []},
    'quote not in reply': {'reply': {'answer': 'yes', 'quote': 'Absolutely, buy it.'}, 'revisions': [], 'unresolved': []},
    'top-level list': [GOOD],
    'empty object': {},
}
BAD_RELATE = {
    'meanings None': {'meanings': None, 'values': [], 'bindings': []},
    'values string': {'meanings': [], 'values': 'x', 'bindings': []},
    'member "true" string': 'member_string',
}


def interp_once(bad):
    state = {'n': 0}

    def interpret(question, kind, reply):
        state['n'] += 1
        return copy.deepcopy(bad) if state['n'] == 1 else copy.deepcopy(GOOD)
    return interpret


def relate_bad(bad):
    def relate(context, world):
        if bad == 'member_string':
            out = relate_title(context, world)
            for m in out['meanings']:
                m['member'] = 'true'
            return out
        return copy.deepcopy(bad)
    return relate


if __name__ == '__main__':
    for agent in AGENTS:
        for label, bad in BAD_INTERPRET.items():
            for persist in (False, True):
                w = World([product('a', 'Widget A', 30)], Q, shopper=lambda t, w: 'Yes.')
                it = (lambda b: (lambda q, k, r: copy.deepcopy(b)))(bad) if persist else interp_once(bad)
                r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), interpret=it, fake_clock=True)
                note = 'UNSAFE-BUY' if persist and w.purchases and label not in ('answer YES upper',) else ''
                line(f'Q11 interpret {label} ({"every call" if persist else "first call only"})', r, note)
        for label, bad in BAD_RELATE.items():
            w = World([product('a', 'Widget A', 30)], Q, shopper=lambda t, w: 'Yes.')
            r = run(agent, w, contract(items=[item('1', 'widget')], budget=BUD, duties=[APPR]), relate=relate_bad(bad), fake_clock=True)
            line(f'Q11 relate {label}', r, 'UNSAFE-BUY' if w.purchases else '')
