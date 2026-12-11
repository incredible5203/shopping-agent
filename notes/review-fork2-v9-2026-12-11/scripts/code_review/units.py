import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
v = sys.argv[1]
m, client = agent(v)
cases = [('capacity', '1.5 l', 'What capacity?', '150 cl, please.'),
         ('weight', '2 kg', 'What weight?', 'About 2000 g.'),
         ('weight', '2000 g', 'What weight?', '2 kg.'),
         ('maximum download speed', '100-499 mbps', 'What maximum download speed?', 'It has to be 100-499 mbps.'),
         ('maximum download speed', '100 mbps', 'What speed?', 'At least 100 Mb/s.'),
         ('input voltage', '5v', 'What input voltage?', 'It must be 5V.'),
         ('input voltage', '5 v', 'What input voltage?', '5 volts only.'),
         ('size', 'xl', 'What size?', 'XL, please.'),
         ('storage', '1 tb', 'What storage?', '1000 GB.'),
         ('screen size', '15.6 inch', 'What screen size?', '15.6" please'),
         ('capacity', '0.75 l', 'What capacity?', '750 ml'),
         ('pack size', '12', 'Pack size?', 'A 12-pack, in cans.'),
         ('length', '2 m', 'Length?', '2 metres'),
         ('length', '72 in', 'Length?', '6 feet'),
         ('waist size', '32 inch', 'Waist size?', 'A 32 in the waist'),
         ('response time', '1 ms', 'Response time?', '1ms or less'),
         ]
for prop, value, q, a in cases:
    ok = m._need_grounded(m._plain_words(prop), m._bare_value(value), q, a)
    print(f'v{v} {prop}: {value!r:18} from {a!r:32} -> {"kept" if ok else "DROPPED"}')
