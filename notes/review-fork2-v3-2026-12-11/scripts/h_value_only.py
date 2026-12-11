"""v3's reply filter H (`named_needs`) on replies that state a value without naming the property.
H keeps a heard need only when every word of its property appears in the shopper's replies.
Usage: python3 -I h_value_only.py AGENT_PATH FORK2_CHECKS_FINISH_PY"""
import runpy
import sys

LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
ep, store = LIB['episode'](m, client, [LIB['listing']('p-a00001', 'Shirts', 10, {'material': 'cotton'})], [('shirt', 'Shirts', 1, [])], budget=1000)
if not hasattr(ep, 'named_needs'):
    sys.exit('no named_needs in this version')
CASES = [('What material would you like for the shirt?', 'Cotton only, please.', 'material: cotton'),
         ('What colour would you like for the shirt?', 'Navy, nothing else.', 'colour: navy'),
         ('What size would you like for the shirt?', 'It has to be a large.', 'size: large'),
         ('What pack type would you like for the cola?', 'Singles only, no multipacks.', 'pack type: single'),
         ('What material would you like for the shirt?', "I'm firm on material: cotton.", 'material: cotton')]
for question, reply, need in CASES:
    out = ep.named_needs([(1, question, reply)], {'needs': [{'item': 1, 'need': need}]})
    print('kept   ' if out.get('needs') else 'DROPPED', '|', question, '->', reply, '|', need)
