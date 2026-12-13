"""F1-E, independent: needs/records where the value sits under a differently named key, but F1 does not see it.
silent_on on v13 and v14 (True = silent: silent_hold would search/swap). Replica record shape.
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1-verify')
import vlib as V

ALL = V.load_all()
A = 'p-a00000000001'
CASES = [
    ('alternatives: "red or blue" vs finish red', 'color: red or blue', {'finish': 'red', 'material': 'cotton'}, {}),
    ('alternatives: "red or blue" vs finish "red"; plain "red" control', 'color: red', {'finish': 'red', 'material': 'cotton'}, {}),
    ('bound: at least 50 inches vs display 55 inches', 'screen size: at least 50 inches', {'display': '55 inches', 'panel': 'led'}, {}),
    ('bound: under 30 inches vs dimensions 25 inches tall', 'height: under 30 inches', {'dimensions': '25 inches tall', 'material': 'oak'}, {}),
    ('list-valued fact', 'color: red', {'shades': ['red', 'blue'], 'material': 'cotton', 'fit': 'regular'}, {}),
    ('nested fact inside the block', 'color: red', {'look': {'shade': 'red', 'tone': 'warm'}, 'material': 'cotton', 'fit': 'regular'}, {}),
    ('second, smaller dict block holds the value', 'color: red', {'material': 'cotton', 'fit': 'regular', 'origin': 'pt'}, {'extras': {'trim': 'red', 'care': 'wash'}}),
    ('second, larger dict block (seller) chosen over facts', 'color: red', {'shade': 'red', 'material': 'cotton'}, {'seller': {'name': 'Acme', 'city': 'Oslo', 'rating': 4.5}}),
]
for title, need, facts, top in CASES:
    row = [title, need]
    for ver in ('v13', 'v14'):
        m, c = ALL[ver]
        recs = {A: V.rec(A, 'thing classic', 'Things', 50, facts, **top)}
        ep, shop = V.make(m, c, recs, [('thing', 'Things', 1, [need])], {A: 1}, seen=[A])
        row.append(f'{ver}: in_full={A in ep.full} block={sorted((m._fact_block(ep.full.get(A) or {}) or {}).keys())} silent_on={ep.silent_on(A, need)}')
    print(' | '.join(row))
