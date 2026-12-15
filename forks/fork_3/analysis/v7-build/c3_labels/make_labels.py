"""C3's independent label set (fork_3 v6 plan, section 2, C3), written and committed before C3 is coded.

Each label is a reading of what a shopper who states the exclusion means, applied to one catalogue listing's value of
the property. It is not derived from word overlap or from any version of `_shuns_ok`:
- "excluded": the listing has the excluded thing (an exclusion test must not accept it);
- "allowed": the listing clearly does not (a right accept);
- "unclear": meaning alone does not settle it (reported only).
The table below is the reading, keyed by (wording, value). For every key, up to two listings of the replica catalogue
whose field holds that value are drawn (the first by id order), so the set checks values as listings state them.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/c3_labels/make_labels.py > forks/fork_3/analysis/v6-build/c3_labels/labels.jsonl
"""
import gzip
import json

READING = {
    ('pack type', 'pack type: excluding multipacks'): {
        'multipack': 'excluded', '6-pack': 'excluded', 'single': 'allowed', 'large serve': 'unclear', 'carton': 'unclear',
        'blister pack': 'unclear'},
    ('pack type', 'pack type: not a multi-pack'): {
        'multipack': 'excluded', '6-pack': 'excluded', 'single': 'allowed', '1 bag': 'allowed', 'jar': 'allowed'},
    ('sleeve length', 'sleeve length: not short sleeve'): {
        'short sleeve': 'excluded', 'short': 'excluded', 'long': 'allowed', 'long sleeve': 'allowed', 'full sleeve': 'allowed',
        '3/4 sleeve': 'allowed', 'half sleeve': 'unclear', 'sleeveless': 'unclear'},
    ('sleeve', 'sleeve: excluding short sleeved'): {
        'short sleeve': 'excluded', 'short sleeved': 'excluded', 'Short': 'excluded', 'Long': 'allowed', 'long sleeve': 'allowed',
        'Long sleeve': 'allowed', 'half sleeve': 'unclear'},
    ('sleeve length', 'sleeve length: no long sleeves'): {
        'long': 'excluded', 'long sleeve': 'excluded', 'full sleeve': 'excluded', 'short sleeve': 'allowed', 'short': 'allowed',
        'sleeveless': 'allowed', '3/4': 'unclear'},
    ('closure', 'closure: not lace-up'): {
        'lace-up': 'excluded', 'slip-on': 'allowed', 'slip on': 'allowed', 'zip': 'allowed', 'buckle': 'allowed'},
    ('closure', 'closure: no laces'): {
        'lace-up': 'excluded', 'slip-on': 'allowed', 'buckle': 'allowed', 'zip': 'allowed'},
    ('closure', 'closure: without zipper'): {
        'zip': 'excluded', 'half zip': 'excluded', 'lace-up': 'allowed', 'button': 'allowed', 'slip on': 'allowed'},
    ('material', 'material: not leather'): {
        'leather': 'excluded', 'cotton': 'allowed', 'polyester': 'allowed', 'rubber': 'allowed', 'pu leather': 'unclear', 'pu': 'unclear'},
    ('material', 'material: no cotton'): {
        'cotton': 'excluded', '100% cotton': 'excluded', 'cotton spandex': 'excluded', 'polyester': 'allowed', 'pvc': 'allowed',
        'leather': 'allowed'},
    ('plug type', 'plug type: not 2 pin'): {
        '2 pin': 'excluded', 'uk': 'allowed', 'us': 'unclear', 'universal': 'unclear', 'eu': 'unclear'},
    ('neckline', 'neckline: not v-neck'): {
        'v-neck': 'excluded', 'crew': 'allowed', 'round-neck': 'allowed', 'round neck': 'allowed', 'hooded': 'allowed'},
    ('neckline', 'neckline: no round neck'): {
        'round neck': 'excluded', 'round-neck': 'excluded', 'round': 'excluded', 'crew neck': 'excluded', 'o-neck': 'excluded',
        'v-neck': 'allowed', 'hooded': 'allowed', 'mock': 'unclear'},
    ('heel type', 'heel type: not high heel'): {
        'flats': 'allowed', 'flat heel': 'allowed', 'low-heeled': 'allowed', 'flat': 'allowed', 'cone heel': 'unclear'},
}

products = {}
with gzip.open('notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as source:
    for row in map(json.loads, source):
        p = row.get('detail')
        if p:
            products[p['id']] = p

for (field, wording), table in READING.items():
    for value, label in table.items():
        ids = sorted(i for i, p in products.items() if str((p.get('facts') or {}).get(field)) == value)[:2]
        for ident in ids:
            print(json.dumps({'id': ident, 'field': field, 'value': value, 'wording': wording, 'label': label,
                              'facts': products[ident].get('facts')}, sort_keys=True))
