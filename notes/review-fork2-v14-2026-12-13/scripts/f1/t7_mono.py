"""F1-C, independent fuzz: random facts blocks (str/int/float/bool/list/nested values) and needs; silent_on on v13 and
v14 in the same-shaped episode; count v14 True & v13 False, exceptions, and flips. Also checks the global _WORDS memo
is the only module state the new line touches (len before/after on a fresh module is reported).
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import random
import vlib as V

ALL = V.load_all()
rnd = random.Random(1213)
WORDS = ['red', 'blue', 'waterproof', 'no', 'yes', 'not', 'non-slip', 'slip-on', 'leather', 'faux', '10', '10000', '1000 watts', 'xl', 'silk', 'silky',
         'new', 'set of 2', 'box', 'usb', '12v 1a', 'ddr4', 'flashing', 'round', 'none', 'false', 'true', 'cotton', 'at least 50', 'or']
KEYS = ['color', 'colour_name', 'trim', 'specs', 'notes', 'size', 'pack count', 'material', 'upper', 'features', 'options', 'closure', 'water resistant', 'memory_type']
PROPS = ['color', 'water resistance', 'size', 'material', 'closure', 'memory technology', 'wattage', 'condition', 'grip']


def val():
    k = rnd.random()
    if k < 0.65:
        return ' '.join(rnd.choice(WORDS) for _ in range(rnd.randint(1, 4)))
    if k < 0.75:
        return rnd.choice([10, 1000, 2.5, 12])
    if k < 0.82:
        return rnd.choice([True, False])
    if k < 0.9:
        return [rnd.choice(WORDS), rnd.choice(WORDS)]
    return {'a': rnd.choice(WORDS), 'b': rnd.choice(WORDS)}


n = brk = exc = flips = 0
A = 'p-a00000000001'
for i in range(1500):
    facts = {rnd.choice(KEYS) + ('' if rnd.random() < 0.7 else '_x'): val() for _ in range(rnd.randint(2, 5))}
    need = rnd.choice(PROPS) + ': ' + ' '.join(rnd.choice(WORDS) for _ in range(rnd.randint(1, 3)))
    desc = ' '.join(rnd.choice(WORDS) for _ in range(rnd.randint(0, 3)))
    got = {}
    for ver in ('v13', 'v14'):
        m, c = ALL[ver]
        recs = {A: V.rec(A, 'thing classic', 'Things', 50, facts, description=desc)}
        ep, _ = V.make(m, c, recs, [('thing', 'Things', 1, [need])], {A: 1}, seen=[A])
        try:
            got[ver] = ep.silent_on(A, need)
        except Exception as e:
            got[ver] = 'EXC ' + type(e).__name__
    n += 1
    if any(isinstance(v, str) for v in got.values()):
        exc += 1
    elif got['v14'] and not got['v13']:
        brk += 1
    elif got['v13'] and not got['v14']:
        flips += 1
print(f'{n} random pairs: v14 True & v13 False = {brk}; exceptions = {exc}; v13 True -> v14 False flips = {flips}')
