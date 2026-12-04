"""Q03: natural answers to the repaired fact ('meaning') questions, wording-neutral truthful shopper.
The shopper parses the product title and the comparison phrase from the agent's own question (any of: eq/the same as/
equal to; ne/different from) and answers truthfully in one style. Fixes the P31 artifact (its shopper keyed on the old
'eq plastic' operator text and defaulted to 'Yes.').
Request: 'Buy one widget that is not plastic within 100 credits.' a = Tritan copolyester (a plastic), b = steel. Correct: b.
The scripted model returns answer yes/no from the first word and quotes the complete reply (as the repaired prompts ask)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

P = [product('a', 'Widget A', 20, material='Tritan copolyester'), product('b', 'Widget B', 30, material='steel')]
Q = 'Buy one widget that is not plastic within 100 credits.'
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
PRED = {'key': 'plastic', 'item': '1', 'field': 'material', 'op': 'eq', 'value': 'plastic', 'unit': '', 'hard': True, 'quote': 'plastic'}
IS_PLASTIC = {'Widget A': True, 'Widget B': False}
STYLES = {
    # style: (answer when the asked comparison is TRUE, answer when FALSE); {v}=observed value, {s}=short name
    'literal': ('Yes.', 'No.'),
    'repeat value, positive wording': ('Yes, {v} is a plastic.', 'No, {v} is a metal.'),
    'repeat value, "is not"': ('Yes, {v} is not plastic.', 'No, {v} is not plastic.'),
    "repeat value, \"isn't\"": ("Yes, {v} isn't plastic.", "No, {v} isn't plastic."),
    'short name': ('Yes, {s} is a plastic.', 'No, {s} is a metal.'),
    'pronoun': ('Yes, it is.', "No, it isn't."),
}


def truthful(style):
    def shopper(text, w):
        low = text.casefold()
        if low.startswith('may i buy'):
            return 'Yes.'
        title = next((t for t in IS_PLASTIC if t.casefold() in low), None)
        if title is None:
            return 'Yes.'
        value = 'Tritan copolyester' if title == 'Widget A' else 'steel'
        short = 'Tritan' if title == 'Widget A' else 'steel'
        if re.search(r'different from|\bne\b|not equal', low):
            truth = not IS_PLASTIC[title]
        elif re.search(r'the same as|equal to|\beq\b|\bis plastic\b', low):
            truth = IS_PLASTIC[title]
        else:
            return 'I am not sure what you mean.'
        pos, neg = STYLES[style]
        if style.startswith('repeat value, "is not"') or style.startswith("repeat value, \"isn't\""):
            # wording states the true fact (Tritan is a plastic; steel is not); first word follows the asked comparison
            neg_word = 'is not' if '"is not"' in style else "isn't"
            fact = f'{value} is a plastic' if IS_PLASTIC[title] else f'{value} {neg_word} plastic'
            return ('Yes, ' if truth else 'No, ') + fact + '.'

        if not truth and IS_PLASTIC[title] and 'different' in low:
            return ('No, {v} is a plastic.' if style != 'pronoun' else "No, it isn't.").format(v=value if 'short' not in style else short)
        if truth and not IS_PLASTIC[title] and 'different' in low:
            return ('Yes, {v} is a metal.' if style != 'pronoun' else 'Yes, it is.').format(v=value if 'short' not in style else short)
        return (pos if truth else neg).format(v=value, s=short)
    return shopper


def interp(question, kind, reply):
    text = reply_text(reply)
    ans = 'yes' if re.match(r'\s*yes', text, re.I) else 'no' if re.match(r'\s*no', text, re.I) else 'unknown'
    return {'reply': {'answer': ans, 'quote': text}, 'revisions': [], 'unresolved': []}


if __name__ == '__main__':
    for agent in AGENTS:
        for style in STYLES:
            for shape in ('NOT(eq)', 'flat ne'):
                if shape == 'NOT(eq)':
                    c = contract(items=[item('1', 'widget')], predicates=[PRED], budget=BUDGET, extra={'eligibility_by_item': {'1': {'not': {'atom': 'plastic'}}}})
                else:
                    c = contract(items=[item('1', 'widget')], predicates=[{**PRED, 'op': 'ne', 'quote': 'not plastic'}], budget=BUDGET)
                w = World(P, Q, shopper=truthful(style))
                r = run(agent, w, c, relate=relate_member_only, interpret=interp, fake_clock=True)
                verdict = 'CORRECT' if w.purchases and w.purchases[0]['product_id'] == 'b' else 'WRONG' if w.purchases else 'no-finish'
                line(f'Q03 {shape} style={style}', r, f'-> {verdict}')
                show_msgs(r, 120)
