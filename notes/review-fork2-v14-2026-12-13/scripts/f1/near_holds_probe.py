"""The loose paths of _near_holds that F1 now applies to every facts value (v14 working source, read-only, no model).
Prints _near_holds(wanted, have) for value-only cases: negation after the value, yes/no, bare numbers, prefix words,
and the joined-substring path that lets '2.5' match '25'."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import hashlib
import vlib as V

m, _ = V.load_all()['v14']
print('v14 source sha256', hashlib.sha256(open(V.PATHS['v14'], 'rb').read()).hexdigest()[:8])
CASES = [
    ('waterproof', 'Waterproof: No'), ('waterproof', 'false'), ('yes', 'yes'), ('10', '10'), ('10', '10 oz'),
    ('leather', 'faux leather'), ('silk', 'silky'), ('1000 watts', '10000 watts'),
    ('2.5', '256-bit aes'), ('2.5', '25°C to 70°C'), ('2.5', '12.5'), ('2.5', '256gb ssd'), ('2.5', '2.5 inch'), ('2.5', '3.5"'),
]
for want, have in CASES:
    print(f'_near_holds({want!r}, {have!r}) = {m._near_holds(want, have)}')
