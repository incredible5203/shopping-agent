"""v4's D5 (`grounded_needs`) on value-only answers, invented needs, and a few harder forms.
Usage: python3 -I d5_cases.py AGENT_PATH FORK2_CHECKS_FINISH_PY"""
import runpy, sys
LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
ep, store = LIB['episode'](m, client, [LIB['listing']('p-a00001', 'Shirts', 10, {'material': 'cotton'})], [('shirt', 'Shirts', 1, [])], budget=1000)
fn = getattr(ep, 'grounded_needs', None) or getattr(ep, 'named_needs')
CASES = [
    ('true, value only', 'What material would you like for the shirt?', 'Cotton only, please.', 'material: cotton'),
    ('true, value only', 'What colour would you like for the shirt?', 'Navy, nothing else.', 'colour: navy'),
    ('true, value only', 'What size would you like for the shirt?', 'It has to be a large.', 'size: large'),
    ('true, value only', 'What pack type would you like for the cola?', 'Singles only, no multipacks.', 'pack type: single'),
    ('true, template', 'What material would you like for the shirt?', "I'm firm on material: cotton.", 'material: cotton'),
    ('true, a number', 'What screen size would you like for the TV?', 'Nothing under 43 inches.', 'screen size: at least 43 inch'),
    ('true, negation', 'What colour would you like for the shirt?', 'Anything but black.', 'colour: not black'),
    ('true, other property', 'What pack size would you like for the coffee capsules?', 'I have thought it through on pack type, and only single will do.', 'pack type: single'),
    ('invented, filler', 'What delivery would you like for the router?', "I don't mind, just as long as it's quick.", 'speed: quick'),
    ('invented, filler asked', 'What speed would you like for the router?', "I don't mind, just as long as it's quick.", 'speed: quick'),
    ('invented, no preference', 'What colour would you like for the shirt?', 'Any colour is fine by me.', 'colour: any'),
    ('invented, item name', 'What season would you like for the fall/winter boots?', 'No preference on season.', 'season: fall/winter'),
]
for label, q, a, need in CASES:
    out = fn([(1, q, a)], {'needs': [{'item': 1, 'need': need}]})
    print(f"{'kept   ' if out.get('needs') else 'dropped'} | {label:24s} | {q} -> {a} | {need}")
