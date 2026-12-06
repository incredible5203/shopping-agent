"""D1: does the new comparison-coverage gate (verify_money_coverage / price_interval_coverage)
reject ordinary physical-dimension comparisons that the compiler represents honestly?
World: one widget A (capacity 20000 mAh, 30 credits). Contract: budget 100 credits + one hard predicate.
Shopper says 'Yes.' to everything (only relevant if a question is asked)."""
from common import *

def case(query, field, quote, value, unit, op, raw=20000, punit='mAh'):
    c = h.contract(items=[h.item('1', 'widget')], predicates=[{'key': 'dim', 'item': '1', 'field': field, 'op': op, 'value': value, 'unit': unit, 'hard': True, 'quote': quote}],
                   budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
    next(a for a in c['actions'] if a['role'] == 'detail')['records']['units'] = ['units']
    p = h.product('a', 'Widget A', 30, **{field: raw}); p['units'] = {field: punit}
    return c, p

CASES = [
    # (label, query, field, quote, value, unit, op, raw, punit)
    ('test shape', 'Buy one widget within 100 credits. Require at least 10000 mAh.', 'capacity', 'at least 10000 mAh', 10000, 'mAh', 'ge', 20000, 'mAh'),
    ('field-op shape', 'Buy one widget within 100 credits, capacity at least 10000 mAh.', 'capacity', 'capacity at least 10000 mAh', 10000, 'mAh', 'ge', 20000, 'mAh'),
    ('trailing noun', 'Buy one widget within 100 credits with at least 10000 mAh capacity.', 'capacity', 'at least 10000 mAh capacity', 10000, 'mAh', 'ge', 20000, 'mAh'),
    ('trailing noun, bare quote', 'Buy one widget within 100 credits with at least 10000 mAh capacity.', 'capacity', 'at least 10000 mAh', 10000, 'mAh', 'ge', 20000, 'mAh'),
    ('of-complement', 'Buy one widget within 100 credits with a capacity of at least 10000 mAh.', 'capacity', 'capacity of at least 10000 mAh', 10000, 'mAh', 'ge', 20000, 'mAh'),
    ('noun phrase prefix', 'Buy one widget within 100 credits. I want a widget with at least 10000 mAh.', 'capacity', 'at least 10000 mAh', 10000, 'mAh', 'ge', 20000, 'mAh'),
    ('weight under', 'Buy one widget within 100 credits that weighs under 2 kg.', 'weight', 'weighs under 2 kg', 2, 'kg', 'lt', 1.5, 'kg'),
    ('weight under bare', 'Buy one widget within 100 credits that weighs under 2 kg.', 'weight', 'under 2 kg', 2, 'kg', 'lt', 1.5, 'kg'),
    ('RAM 16GB', 'Buy one widget within 100 credits with at least 16GB of RAM.', 'ram', 'at least 16GB of RAM', 16, 'GB', 'ge', 32, 'GB'),
    ('screen inches', 'Buy one widget within 100 credits; the screen must be at least 15 inches.', 'screen', 'screen must be at least 15 inches', 15, 'inches', 'ge', 16, 'inches'),
    ('control no operator', 'Buy one widget within 100 credits with 20000 mAh capacity.', 'capacity', '20000 mAh capacity', 20000, 'mAh', 'eq', 20000, 'mAh'),
]
for name, target in ALL:
    for label, q, field, quote, value, unit, op, raw, punit in CASES:
        c, p = case(q, field, quote, value, unit, op, raw, punit)
        w = h.World([p], q, shopper=lambda t, w: 'Yes.')
        r = run(target, w, c, interpret=lambda qq, k, v, target=target: interpreted(target, qq, v))
        print(f'{name:6s} {label:26s} buy={bool(w.purchases)!s:5s} env={len(w.calls):2d} msgs={len(w.messages)} stop={stops(r)[-2:]} err={r.error}', flush=True)
        for m in w.messages[:1]: print(f'        Q({len(m)}): {m[:260]}')
