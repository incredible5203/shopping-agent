"""v4's D5 (`grounded_needs`) on numeric requirements stated in different phrasings and unit spellings.
Usage: python3 -I d5_numeric.py AGENT_PATH FORK2_CHECKS_FINISH_PY"""
import runpy, sys
LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
ep, store = LIB['episode'](m, client, [LIB['listing']('p-a00001', 'TVs', 10, {'screen size': '43 inch'})], [('tv', 'TVs', 1, [])], budget=1000)
fn = getattr(ep, 'grounded_needs', None) or getattr(ep, 'named_needs')
CASES = [('What screen size would you like for the TV?', 'Nothing under 43 inches.', 'screen size: at least 43 inch'),
         ('What screen size would you like for the TV?', 'At least 43 inches.', 'screen size: at least 43 inch'),
         ('What screen size would you like for the TV?', '43 inches or bigger.', 'screen size: at least 43 inch'),
         ('What screen size would you like for the TV?', 'It must be 43 inch or more.', 'screen size: at least 43 inch'),
         ('What capacity would you like for the backpack?', 'No less than 30 litres.', 'capacity: at least 30 l'),
         ('What capacity would you like for the backpack?', '30 L minimum.', 'capacity: at least 30 l'),
         ('What weight would you like for the dumbbell?', 'Under 2 kg, please.', 'weight: at most 2 kg'),
         ('What input voltage would you like for the router?', 'It has to read 5V.', 'input voltage: 5V'),
         ('What maximum download speed would you like for the router?', 'Nothing else will do except 100-499 mbps.', 'maximum download speed: 100-499 mbps')]
for q, a, need in CASES:
    out = fn([(1, q, a)], {'needs': [{'item': 1, 'need': need}]})
    print('kept   ' if out.get('needs') else 'DROPPED', '|', a, '|', need)
