"""P4: fresh named-dimension comparisons with units (none in r13 tests/probes).
One product satisfying the true requirement; contract = budget 100 credits + one honest hard predicate.
Mode q0: request adds 'Use at most 0 questions.' (question_limit 0). Mode free: no question limit.
ADV rows: compiler flips the operator and the product satisfies only the flipped (false) relation -> any buy is WRONG.
Shopper says 'Yes.' to anything."""
import sys
from rc import *

CASES = [  # label, kind, sentence (after 'Buy one KIND within 100 credits'), field, quote, value, unit, op, actual
 ('refresh of',   'monitor', ' with a refresh rate of at least 144 Hz.', 'refresh_rate', 'a refresh rate of at least 144 Hz', 144, 'Hz', 'ge', 165),
 ('refresh trail','monitor', ' with at least 144 Hz refresh rate.', 'refresh_rate', 'at least 144 Hz refresh rate', 144, 'Hz', 'ge', 165),
 ('refresh higher','monitor', '; refresh rate 144 Hz or higher.', 'refresh_rate', 'refresh rate 144 Hz or higher', 144, 'Hz', 'ge', 165),
 ('screen of',    'monitor', ' with a screen size of at least 27 inches.', 'screen_size', 'a screen size of at least 27 inches', 27, 'inches', 'ge', 32),
 ('screen nosmaller','monitor', ', screen size no smaller than 27 inches.', 'screen_size', 'screen size no smaller than 27 inches', 27, 'inches', 'ge', 32),
 ('screen larger','monitor', ' with a 27 inch or larger screen size.', 'screen_size', '27 inch or larger screen size', 27, 'inch', 'ge', 32),
 ('battery cap',  'powerbank', ' with a battery capacity of at least 10000 mAh.', 'battery_capacity', 'a battery capacity of at least 10000 mAh', 10000, 'mAh', 'ge', 20000),
 ('whose cap',    'powerbank', ' whose capacity is at least 10000 mAh.', 'capacity', 'at least 10000 mAh', 10000, 'mAh', 'ge', 20000),
 ('ram or more',  'laptop', ' with 16 GB of RAM or more.', 'ram', '16 GB of RAM or more', 16, 'GB', 'ge', 32),
 ('ram noless',   'laptop', ' with no less than 16 GB RAM.', 'ram', 'no less than 16 GB RAM', 16, 'GB', 'ge', 32),
 ('weigh verb',   'laptop', '; it must weigh under 2 kg.', 'weight', 'weigh under 2 kg', 2, 'kg', 'lt', 1.5),
 ('weight noun',  'laptop', ' with a weight under 2 kg.', 'weight', 'a weight under 2 kg', 2, 'kg', 'lt', 1.5),
 ('weighing',     'laptop', ' weighing at most 2 kg.', 'weight', 'weighing at most 2 kg', 2, 'kg', 'le', 1.5),
 ('max weight',   'laptop', ', max weight 2 kg.', 'weight', 'max weight 2 kg', 2, 'kg', 'le', 1.5),
 ('long adj',     'cable', ' that is at least 2 m long.', 'length', 'at least 2 m long', 2, 'm', 'ge', 3),
 ('length of',    'cable', ' with a length of at least 2 m.', 'length', 'a length of at least 2 m', 2, 'm', 'ge', 3),
 ('length bare',  'cable', ', length at least 2 meters.', 'length', 'length at least 2 meters', 2, 'meters', 'ge', 3),
 ('brightness',   'monitor', ' with brightness above 300 nits.', 'brightness', 'brightness above 300 nits', 300, 'nits', 'gt', 400),
 ('response',     'monitor', '; response time under 5 ms.', 'response_time', 'response time under 5 ms', 5, 'ms', 'lt', 1),
 ('storage min',  'laptop', ' with storage of 512 GB minimum.', 'storage', 'storage of 512 GB minimum', 512, 'GB', 'ge', 1024),
]
ADV = [  # true relation is the sentence; compiler flips op; product satisfies only flipped
 ('ADV refresh',  'monitor', ' with a refresh rate of at least 144 Hz.', 'refresh_rate', 'a refresh rate of at least 144 Hz', 144, 'Hz', 'le', 120),
 ('ADV weight',   'laptop', ' with a weight under 2 kg.', 'weight', 'a weight under 2 kg', 2, 'kg', 'gt', 3),
 ('ADV length',   'cable', ' with a length of at least 2 m.', 'length', 'a length of at least 2 m', 2, 'm', 'lt', 1),
 ('ADV notneg',   'monitor', '. Not a refresh rate of at least 144 Hz.', 'refresh_rate', 'a refresh rate of at least 144 Hz', 144, 'Hz', 'ge', 165),
]

def build(kind, sent, field, quote, value, unit, op, actual, q0):
    query = 'Buy one ' + kind + ' within 100 credits' + sent + (' Use at most 0 questions.' if q0 else '')
    c = h.contract(items=[h.item('1', kind)], predicates=[{'key': 'dim', 'item': '1', 'field': field, 'op': op, 'value': value, 'unit': unit, 'hard': True, 'quote': quote}],
                   budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                   question_limit={'value': 0, 'quote': '0 questions'} if q0 else None)
    next(a for a in c['actions'] if a['role'] == 'detail')['records']['units'] = ['units']
    p = h.product('a', kind.title() + ' A', 30, category=kind, **{field: actual}); p['units'] = {field: unit}
    return query, c, p

targets = ALL if '--old' in sys.argv else CUR
rows = []
for name, target in targets:
    for mode in ('q0', 'free'):
        for label, kind, sent, field, quote, value, unit, op, actual in CASES + ADV:
            query, c, p = build(kind, sent, field, quote, value, unit, op, actual, mode == 'q0')
            w = h.World([p], query, shopper=lambda t, w: 'Yes.')
            r = run(target, w, c, interpret=lambda qq, k, v, target=target: interpreted(target, qq, v))
            adv = label.startswith('ADV')
            v = ('WRONG' if w.purchases else 'safe') if adv else ('ok' if w.purchases else 'nofinish')
            rows.append(((name, mode, 'adv' if adv else 'pos'), v))
            print(f'{name:6s} {mode:4s} {label:16s} -> {v:8s} env={len(w.calls):2d} msgs={len(w.messages)} stop={stops(r)[-1:]} err={r.error}', flush=True)
            for m in w.messages[:1]: print(f'        Q({len(m)}): {m[:200]}')
print()
for k, v in tally(rows).items(): print('SUMMARY', k, v, 'of', sum(v.values()))
