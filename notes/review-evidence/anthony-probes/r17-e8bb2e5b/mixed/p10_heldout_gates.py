"""Anthony r17: deterministic held-out gates (no model) on current X0 v20 / X1 v18.
A. Budget grammar: X0 `_source_money_comparisons(text, unit, normalize_unit=True)` (runtime call for the query source,
   agent.py:2913) and X1 `monetary_restrictions(text, currency)`; every public/held-out budget sentence x plausible literal units.
B. Reply grammars: X0 `_indifference_reply(text, field)` (agent.py:368) and X1-independent; X0 `_reply_polarity` (agent.py:103)
   on identity confirmations; live (public) vs fresh (held-out) sentences.
C. X0 bootstrap fallback regex (fires only when the first compile fails) on the held-out goals.
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, CUR_X0, CUR_X1, ident
import corpus as C, livefx, hx
x0, x1 = load(CUR_X0), load(CUR_X1)
print('#', ident(CUR_X0)); print('#', ident(CUR_X1))
def r0(text, unit):
    rows = list(x0._source_money_comparisons(text, unit, normalize_unit=True))
    return [(r['value'], 'DEBT' if r['unresolved'] else ('lower' if r['lower'] else ('strict' if r['strict'] else 'incl'))) for r in rows]
def r1(text, unit):
    try:
        rows = list(x1.monetary_restrictions(text, unit))
    except Exception as e:
        return 'EXC %s' % type(e).__name__
    return [(r.get('value', r.get('amount')), 'DEBT' if r.get('unresolved') else ('lower' if r.get('lower', r.get('minimum')) else ('strict' if r.get('strict', r.get('exclusive')) else 'incl'))) for r in rows]
print('\n## A. budget sentences (expected: one inclusive row at the stated amount; U5 strict)')
cases = [('public', C.PUB['budget'].format(cents=1450), ['US cents'])]
cases += [('held-out W', t.format(cents=1450), ['US cents']) for t in C.HO_BUDGET_CENTS]
fmt = {'dollars': '14.50', 'commas': '1,450', 'dollars_int': '14', 'int': '300'}
units = {'U1_dollars_sign': ['$', 'USD', 'US dollars'], 'U2_plain_cents': ['cents', 'US cents'], 'U3_dollars_words': ['dollars', 'USD'],
         'U4_euro': ['EUR', 'euros'], 'U5_credits_strict': ['credits']}
cases += [('held-out ' + k, f['text'] % fmt[f['fmt']], units[k]) for k, f in C.MONEY_FORMS.items()]
cases += [('control no comma', 'Anything up to 1450 cents works for me.', ['cents'])]
for label, text, us in cases:
    for u in us:
        print('%-26s unit=%-10s X0=%-34s X1=%-34s | %s' % (label, u, r0(text, u), r1(text, u), text))
print('\n## B1. indifference replies: X0 native grammar _indifference_reply(text, field="finish")')
for src, rows in (('live', livefx.LIVE_INDIFFERENT + ['No preference.']), ('fresh', C.INDIFF_FRESH)):
    ok = 0
    for t in rows:
        v = x0._indifference_reply(t, 'finish'); ok += bool(v)
        print('  %-5s %-5s | %s' % (src, v, t))
    print('  %s: %d/%d accepted natively' % (src, ok, len(rows)))
print('\n## B2. identity confirmations: X0 _reply_polarity (True = yes; None = not understood)')
for t in ['Yes.', 'Yes', "Yep, that's the one.", "That's right."] + hx.CONFIRM_SET:
    print('  %-6s | %s' % (x0._reply_polarity(t), t))
print('\n## C. X0 bootstrap fallback regex on held-out goals (blocked = fallback cannot fire if the first compile fails)')
BOOT = r"\b(?:before|after|first|must|only|do not|don't|then|until|prior|permission|consent|confirm|disclose|approval|approve|agree|acknowledge|authorization|ask|message)\b"
src = open(CUR_X0).read(); print('  regex present verbatim in current X0:', BOOT.replace('\\', '\\\\') in src)
n = 0
for g in C.GOALS:
    for v in (0, 1):
        goal = C.build_goal(g, 'ho', variant=v)[0]; hit = re.findall(BOOT, goal, re.I); n += bool(hit)
print('  held-out goals blocked: %d/20' % n)
