"""Q1: is v14's silent_on False wherever v13's is (it can only fire less)?

Part A: a hand-built grid of records x needs (string facts, a dict facts block, nested blocks, list values, numbers
with units, negated forms, alternatives, ranges), each in its own episode, on v13 and v14.
Part B: a random fuzz of facts blocks and needs (seeded), each in its own episode.
Part C is q1_replica.py.
Reports every (record, need) where v14 is True and v13 False (a monotonicity break) and every flip v13 True -> v14 False.
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
import gzip
import json
import random
import collections
import f1lib as L

BOTH = L.load_both()


def silent(ver, records, need, line, item=('thing', 'Things', 1, [])):
    m, c = BOTH[ver]
    ep, _ = L.build(m, c, records, [item], {line: 1}, told={1: [need]})
    try:
        return ep.silent_on(line, need)
    except Exception as exc:
        return f'EXC {type(exc).__name__}: {exc}'


GRID_FACTS = {
    'flat_strings': None,  # facts given as top-level strings, no facts block
    'trim_color_red_color_blue': {'trim color': 'red', 'color': 'blue', 'material': 'cotton'},
    'trim_red_piping': {'trim': 'red piping', 'material': 'cotton'},
    'accent_red': {'accent': 'red', 'material': 'cotton'},
    'finish_red': {'finish': 'red', 'material': 'cotton'},
    'waterproof_key_no': {'waterproof': 'no', 'material': 'nylon'},
    'specs_waterproof_no': {'specs': 'Waterproof: No', 'material': 'nylon'},
    'specs_waterproof_false': {'specs': 'waterproof: false; breathable: true', 'material': 'nylon'},
    'water_res_not_waterproof': {'water resistance': 'not waterproof', 'material': 'nylon'},
    'care_non_waterproof': {'care': 'non-waterproof', 'material': 'nylon'},
    'waterproofing_none': {'coating': 'waterproofing: none', 'material': 'nylon'},
    'sole_non_slip': {'sole': 'non-slip', 'material': 'rubber'},
    'closure_slip_on': {'closure': 'slip-on', 'material': 'rubber'},
    'style_slip_resistant': {'style': 'slip-resistant', 'material': 'rubber'},
    'pack_count_10': {'pack count': '10', 'material': 'rubber'},
    'pack_count_10_int': {'pack count': 10, 'weight_g': 250},
    'weight_10_oz': {'weight': '10 oz', 'material': 'rubber'},
    'capacity_10000mah': {'capacity': '10000 mAh', 'ports': '2'},
    'microwave_safe_yes': {'microwave safe': 'yes', 'material': 'ceramic'},
    'hood_no': {'hood': 'no', 'material': 'cotton'},
    'feel_silky': {'feel': 'silky polyester', 'fit': 'regular'},
    'upper_faux_leather': {'upper': 'faux leather', 'fit': 'regular'},
    'look_wool_look': {'look': 'wool-look acrylic', 'fit': 'regular'},
    'colors_available': {'colors available': 'red, blue', 'fit': 'regular'},
    'display_55_inches': {'display': '55 inches', 'panel': 'led'},
    'model_xl200': {'model': 'XL-200', 'fit': 'regular'},
    'light_features_flashing': {'light_features': 'flashing', 'power': 'battery'},
    'water_resistant_no_waterproof': {'Water resistant': 'no waterproof', 'fit': 'regular'},
    'nested_only': {'specs': {'general': {'finish': 'red', 'fit': 'regular'}, 'other': {'a': 'b', 'c': 'd'}}},
    'list_values': {'finishes': ['red'], 'fit': 'regular', 'material': 'cotton'},
    'two_blocks_small_has_value': {'facts': {'material': 'cotton', 'fit': 'regular', 'size': 'M'}, 'extra': {'finish': 'red', 'pack': '1'}},
}
GRID_NEEDS = ['color: red', 'color: blue', 'features: waterproof', 'water resistance: waterproof', 'closure: slip-on',
              'sole: non-slip', 'grip: non-slip', 'size: 10', 'wattage: 1000', 'dishwasher safe: yes', 'pockets: no',
              'material: silk', 'material: leather', 'material: wool', 'color: red or blue', 'screen size: at least 50 inches',
              'screen size: 55 inches', 'size: xl', 'light effects: flashing', 'water resistance: no waterproof',
              'color: not red', 'hood: yes', 'pack type: single']


def grid():
    rows = []
    for fname, facts in GRID_FACTS.items():
        for need in GRID_NEEDS:
            if facts is None:
                r = L.rec('p-aaaaaaaaaaa1', 'Plain listing', 'Things', 100, None, color_note='red trim', material='cotton')
            elif fname in ('nested_only', 'list_values', 'two_blocks_small_has_value') and fname != 'list_values':
                r = {'item_id': 'p-aaaaaaaaaaa1', 'title': 'Plain listing', 'category': 'Things', 'price': 100, 'in_stock': True, **facts}
            else:
                r = L.rec('p-aaaaaaaaaaa1', 'Plain listing', 'Things', 100, facts)
            recs = {'p-aaaaaaaaaaa1': r}
            a, b = silent('v13', recs, need, 'p-aaaaaaaaaaa1'), silent('v14', recs, need, 'p-aaaaaaaaaaa1')
            rows.append((fname, need, a, b))
    return rows


KEYS = ['trim', 'accent', 'finish', 'specs', 'care', 'sole', 'closure', 'pack count', 'weight', 'capacity', 'model', 'look',
        'feel', 'upper', 'lining', 'features', 'notes', 'shade', 'power', 'microwave safe', 'hood', 'warranty']
VALS = ['red', 'blue', 'no', 'yes', 'not waterproof', 'waterproof', 'Waterproof: No', 'non-slip', 'slip-on', '10', '10 oz', '100',
        '10000 mAh', '1000 W', 'silky', 'faux leather', 'wool-look', 'XL', 'flashing', 'no flashing', 'red or blue', 'at least 50 inches',
        '55 inches', 'single', 'multipack', 'none', 'false', 'true', 'cotton', 'polyester']
NEED_PROPS = ['color', 'features', 'grip', 'size', 'material', 'power', 'pack type', 'screen size', 'light effects', 'water resistance']


def fuzz(n, seed=20261213):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        k = rnd.randint(2, 5)
        facts = {}
        for key in rnd.sample(KEYS, k):
            v = rnd.choice(VALS)
            facts[key] = int(v) if v.isdigit() and rnd.random() < 0.3 else v
        need = f'{rnd.choice(NEED_PROPS)}: {rnd.choice(VALS)}'
        shape = rnd.random()
        if shape < 0.15:
            r = {'item_id': 'p-bbbbbbbbbbb1', 'title': 'Plain listing', 'category': 'Things', 'price': 100, 'in_stock': True, 'specs': {'block': facts, 'x': {'a': 'b', 'c': 'd'}}}
        elif shape < 0.3:
            r = {'item_id': 'p-bbbbbbbbbbb1', 'title': 'Plain listing', 'category': 'Things', 'price': 100, 'in_stock': True,
                 'attributes': {kk: ([vv] if isinstance(vv, str) and rnd.random() < 0.5 else vv) for kk, vv in facts.items()}}
        else:
            r = L.rec('p-bbbbbbbbbbb1', 'Plain listing', 'Things', 100, facts)
        recs = {'p-bbbbbbbbbbb1': r}
        out.append((json.dumps(r.get('attributes') or r.get('specs'))[:160], need, silent('v13', recs, need, 'p-bbbbbbbbbbb1'), silent('v14', recs, need, 'p-bbbbbbbbbbb1')))
    return out


def main():
    res = {'grid': grid(), 'fuzz': fuzz(3000)}
    for part, rows in res.items():
        breaks = [r for r in rows if r[3] is True and r[2] is not True]
        flips = [r for r in rows if r[2] is True and r[3] is False]
        excs = [r for r in rows if isinstance(r[2], str) or isinstance(r[3], str)]
        print(f'== {part}: {len(rows)} (record, need) pairs; v14 True & v13 not True: {len(breaks)}; flips v13 True -> v14 False: {len(flips)}; exceptions: {len(excs)}')
        for r in breaks + excs:
            print('  BREAK/EXC', r)
        if part == 'grid':
            for r in flips:
                print('  flip', r[0], '|', r[1])
        else:
            c = collections.Counter(r[1].split(':', 1)[1].strip() for r in flips)
            print('  flips by wanted value:', dict(c.most_common()))
    json.dump({k: [list(r) for r in v] for k, v in res.items()}, open(str(L.HERE / 'out/q1_rows.json'), 'w'), indent=0, default=str)


if __name__ == '__main__':
    main()
