import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode = H['L'], H['episode']
ep, st = episode([L('p-x', 'Mugs', 900, {'color': 'red'})], [('mug', 'Mugs', 1, [])], steps=30)
fn = getattr(ep, 'grounded_needs', None) or getattr(ep, 'named_needs')
cases = [
  ('size L normalised', 'What size do you need?', 'Size L, please.', 'size: large'),
  ('number word', 'How many people should the tent sleep?', 'It has to sleep two people.', 'capacity: 2 people'),
  ('yes to a value in the question', 'Do you need it to be waterproof?', 'Yes, it must be.', 'waterproof: yes'),
  ('yes to a value in the question 2', 'Would you like it in cotton?', 'Yes please, cotton is the only thing I wear.', 'material: cotton'),
  ('value-only answer', 'What material would you like?', 'Cotton only, please.', 'material: cotton'),
  ('plural boxes', 'How should it be packaged?', 'In boxes, please.', 'packaging: box'),
  ('negation', 'Any colour you want to avoid?', 'Not red, please.', 'color: not red'),
  ('or-list partially said', 'Which colour?', 'Black.', 'color: black or navy'),
  ('blade length via size question', 'What size blade?', 'A 12-inch blade.', 'blade length: 12 inch'),
  ('value with unit glued', 'How big a capacity?', '1.5L would be great.', 'capacity: 1.5 l'),
  ('pointing need', 'Which colour?', 'The same colour as the kettle Ovarno sells.', 'color: same as the kettle Ovarno sells'),
  ('need with no colon', 'Anything else?', 'It should be dishwasher safe.', 'dishwasher safe'),
]
for name, q, a, need in cases:
    out = fn([(1, q, a)], {'needs': [{'item': 1, 'need': need}]})
    kept = [e['need'] for e in out.get('needs', [])]
    print(('kept   ' if kept else 'DROPPED'), '|', name, '|', need)
