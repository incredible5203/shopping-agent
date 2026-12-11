import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
G = getattr(m, '_need_grounded', None)
cases = [
 # (kind, question, answer, need)
 ('invented', 'Do you have a season in mind for the boots?', 'No preference on season.', 'season: fall/winter'),
 ('invented', 'Any particular colour you want?', "Colour isn't important to me.", 'colour: black'),
 ('invented', 'What material would you like?', "I'm not fussy about the material.", 'material: cotton'),
 ('invented', 'Does the size matter?', 'Size does not matter, honestly.', 'size: m'),
 ('invented', 'What size should it be?', 'Any size is fine.', 'size: large'),
 ('true', 'Should it be sugar free?', 'Yes.', 'dietary: sugar free'),
 ('true', 'Do you want the large serve pack?', 'Yes please, that one.', 'pack type: large serve'),
 ('true', 'Would you like a single can or a multipack?', 'Single, please.', 'pack type: single'),
 ('true', 'How big should the screen be?', 'Forty-three inches at least.', 'screen size: at least 43 inch'),
 ('true', 'How many cans in the pack?', 'Twenty-four cans.', 'pack size: 24'),
 ('true', 'What capacity?', 'Half a litre is enough.', 'capacity: 500 ml'),
 ('true', 'What capacity?', 'Fifteen litres.', 'capacity: 15 l'),
 ('true', 'How many pairs?', 'A pair is enough.', 'quantity: 2'),
 ('true', 'What colour?', 'Grey.', 'colour: gray'),
 ('true', 'Which flavour?', 'Strawberry jam, please.', 'flavor: strawberry'),
 ('true', 'Any closure preference?', 'Slip-ons, nothing with laces.', 'closure: slip-on'),
]
for kind, q, a, need in cases:
    ep, _ = LIB['episode'](m, client, [], [('x', 'X', 1, [])])
    out = ep.grounded_needs([(1, q, a)], {'needs': [{'item': 1, 'need': need}]})
    kept = bool(out.get('needs'))
    flag = 'OK ' if kept == (kind == 'true') else 'BAD'
    print(flag, kind, '|', q, '|', a, '|', need, '->', 'kept' if kept else 'dropped')
