import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode = H['L'], H['episode']
ep, st = episode([L('p-x', 'Mugs', 900, {'color': 'red'})], [('mug', 'Mugs', 1, [])], steps=30)
fn = getattr(ep, 'grounded_needs', None) or getattr(ep, 'named_needs')
cases = [
  ('size XL vs extra large', 'Anything about the size?', 'The size should be extra large.', 'size: XL'),
  ('inches plural', 'Anything about the length?', 'The length should be 12 inches.', 'length: 12 inch'),
  ('litres vs liter', 'What capacity?', 'A capacity of two litres.', 'capacity: 2 liter'),
  ('pack of six', 'Pack size?', 'A pack size of six, please.', 'pack size: 6'),
  ('women sizing', 'Which size?', "Size 8 in women's.", 'size: 8'),
  ('glasses', 'What kind of material?', 'Material should be glass.', 'material: glass'),
  ('batteries', 'Power source?', 'The power source has to be batteries.', 'power source: battery'),
]
for name, q, a, need in cases:
    out = fn([(1, q, a)], {'needs': [{'item': 1, 'need': need}]})
    kept = [e['need'] for e in out.get('needs', [])]
    print(('kept   ' if kept else 'DROPPED'), '|', name, '|', need)
