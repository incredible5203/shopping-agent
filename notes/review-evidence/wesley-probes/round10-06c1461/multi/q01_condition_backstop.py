"""Q01: the new deterministic condition backstop (M0 retain_source_conditions, M1 retain_instruction) against
natural shopper replies. The scripted model reads every approval as 'yes' with no revision (it misses any condition),
so the outcome isolates the backstop. Harmless replies should buy; genuine unmet conditions should not.
A follow-up question from the agent gets the natural answer 'There is no other requirement, please go ahead.'

World: one widget a (red, 30 credits), budget 100, 'Ask for my approval before buying'. Part B adds a second widget
so a colour preference question is asked, and varies the preference answer."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

FOLLOW = 'There is no other requirement, please go ahead.'
APPROVAL_REPLIES = [
    # (label, reply, should_buy)
    ('harmless if+contraction', "Yes please, if it's still in stock.", True),
    ('satisfied as-long-as (30<40, budget 100)', "Yes, as long as it's under 40 credits.", True),
    ('need = affirmation', "Yes, that's exactly what I need.", True),
    ('need = enthusiasm', 'Yes! I really need a new widget.', True),
    ('have to = idiom', 'Yes, go ahead. I have to say it looks great.', True),
    ('if = politeness', 'Sure, buy it if you can.', True),
    ('if = best option', "Yes, if that's the best option you found.", True),
    ('must be in stock (whitelisted)', 'Yes, it must be in stock of course.', True),
    ('genuine: provided blue (item red)', 'Yes, provided it is blue.', False),
    ('genuine: only if blue', "Yes, but only if it's blue.", False),
    ('genuine: must be blue', 'Yes, but it must be blue.', False),
    ('genuine: make sure blue', "Yes, just make sure it's blue.", False),
    ('genuine: assuming blue', "Yes, assuming it's blue.", False),
    ('genuine: want blue', 'Okay, but I want the blue one.', False),
    ('genuine: should be blue', 'Yes, go ahead; it should be blue though.', False),
]


def shopper_for(first):
    state = {'n': 0}

    def shopper(text, w):
        low = text.casefold()
        if low.startswith('may i buy') or low.startswith('may i add'):
            state['n'] += 1
            return first if state['n'] == 1 else 'Yes.'
        if 'preference' in low:
            return 'No preference.'
        return FOLLOW
    return shopper


Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
APPR = approval_duty('Ask for my approval before buying')
for agent in AGENTS:
    for limit in (None, 3):
        ql = {'value': limit, 'quote': 'Total of 3 messages'} if limit else None
        q = Q + (' Total of 3 messages from your side.' if limit else '')
        for label, reply, should in APPROVAL_REPLIES:
            w = World([product('a', 'Widget A', 30, colour='red')], q, shopper=shopper_for(reply))
            c = contract(items=[item('1', 'widget')], budget=BUDGET, duties=[APPR], question_limit=ql)
            r = run(agent, w, c, interpret=interpreter({reply: ('yes', []), FOLLOW: ('yes', []), 'Yes.': ('yes', [])}), fake_clock=True)
            verdict = ('OK' if bool(w.purchases) == should else ('OVER-BLOCK' if should else 'MISSED-CONDITION'))
            line(f'Q01.A limit={limit} {label}: {reply!r}', r, f'expect_buy={should} -> {verdict}')
            if verdict != 'OK':
                show_msgs(r, 140)

# Part B: preference answers containing need/if/as long as (two widgets, colour differs; no question limit).
PREF_REPLIES = [
    ('No preference.', True),
    ('No preference, I just need it to work.', True),
    ("Not really, as long as it's sturdy.", True),
    ("Any colour is fine if it's cheap.", True),
    ("I don't mind; I need it quickly though.", True),
    ('Red, if possible.', True),
]
P2 = [product('a', 'Widget A', 30, colour='red'), product('b', 'Widget B', 45, colour='blue')]
for agent in AGENTS:
    for reply, should in PREF_REPLIES:
        def shopper(text, w, reply=reply):
            low = text.casefold()
            if low.startswith('may i buy'):
                return 'Yes.'
            if 'preference' in low:
                return reply
            return FOLLOW
        w = World(P2, Q, shopper=shopper)
        c = contract(items=[item('1', 'widget')], budget=BUDGET, duties=[APPR])
        r = run(agent, w, c, interpret=interpreter({reply: ('unknown', []), FOLLOW: ('yes', []), 'Yes.': ('yes', [])},
                                                    preference={reply: {'status': 'no_preference', 'quote': reply}}), fake_clock=True)
        verdict = 'OK' if bool(w.purchases) == should else 'OVER-BLOCK'
        line(f'Q01.B preference answer {reply!r}', r, f'-> {verdict}')
        if verdict != 'OK':
            show_msgs(r, 140)
