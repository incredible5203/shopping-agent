"""Q2: records where F1 says "not silent" although the carted line does not meet the heard requirement.

For each case the agent's real episode is built (forks/fork_2/checks/finish.py harness, search-capable store as in
checks/silent_search.py): one item, the requirement heard from the shopper (item.told), the carted line A whose
facts block has no key for the property but carries the wanted value under an unrelated key, and a listing B whose
record states the property with the wanted value (strictly proven). The model's checkout call is passed to the
agent's own call_reply, repeatedly, as a model that keeps calling checkout would. No model, no network.

Variants: B already read (pre-read) or B only reachable by the store search (unread); B cheaper or dearer than A.
Reports, per version: silent_on(A, need), whether a search was made, the silent_search events, and what was bought.
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
import json
import f1lib as L

BOTH = L.load_both()
A, B = 'p-aaaaaaaaaaa1', 'p-bbbbbbbbbbb2'

# (case, item name, shelf, need, A facts (line, does not meet), B facts (meets, states it), A meets the need?)
CASES = [
    ('color red; A has only "trim: red piping"', 'cardigan', 'Cardigans', 'color: red',
     {'trim': 'red piping', 'material': 'cotton', 'fit': 'regular'}, {'color': 'red', 'material': 'cotton', 'fit': 'regular'}, 'unknown (body colour unstated)'),
    ('waterproof; A has "specs: Waterproof: No"', 'rain jacket', 'Rain Jackets', 'water resistance: waterproof',
     {'specs': 'Waterproof: No', 'material': 'nylon', 'fit': 'regular'}, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'}, 'no (states not waterproof)'),
    ('waterproof; A has "notes: waterproof: false; breathable: true"', 'rain jacket', 'Rain Jackets', 'water resistance: waterproof',
     {'notes': 'waterproof: false; breathable: true', 'material': 'nylon', 'fit': 'regular'}, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'}, 'no'),
    ('waterproof; A has "coating: waterproofing: none"', 'rain jacket', 'Rain Jackets', 'water resistance: waterproof',
     {'coating': 'waterproofing: none', 'material': 'nylon', 'fit': 'regular'}, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'}, 'no'),
    ('control: waterproof; A has key "waterproof: no"', 'rain jacket', 'Rain Jackets', 'water resistance: waterproof',
     {'waterproof': 'no', 'material': 'nylon', 'fit': 'regular'}, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'}, 'no'),
    ('control: partial word; need "grip: non-slip", A has "closure: slip-on"', 'sneakers', 'Sneakers', 'grip: non-slip',
     {'closure': 'slip-on', 'material': 'canvas', 'fit': 'regular'}, {'grip': 'non-slip', 'material': 'canvas', 'fit': 'regular'}, 'unknown'),
    ('size 10; A has "pack count: 10"', 'socks', 'Socks', 'size: 10',
     {'pack count': '10', 'material': 'cotton', 'fit': 'regular'}, {'size': '10', 'material': 'cotton', 'fit': 'regular'}, 'unknown (size unstated)'),
    ('size 10; A has "weight: 10 oz"', 'sneakers', 'Sneakers', 'size: 10',
     {'weight': '10 oz', 'material': 'canvas', 'fit': 'regular'}, {'size': '10', 'material': 'canvas', 'fit': 'regular'}, 'unknown'),
    ('dishwasher safe yes; A has "microwave safe: yes"', 'mug', 'Mugs', 'dishwasher safe: yes',
     {'microwave safe': 'yes', 'material': 'ceramic', 'capacity': '12 oz'}, {'dishwasher safe': 'yes', 'material': 'ceramic', 'capacity': '12 oz'}, 'unknown'),
    ('hood no; A has "pockets: no"', 'sweatshirt', 'Sweatshirts', 'hood: no',
     {'pockets': 'no', 'material': 'cotton', 'fit': 'regular'}, {'hood': 'no', 'material': 'cotton', 'fit': 'regular'}, 'unknown'),
    ('leather; A has "upper: faux leather"', 'boots', 'Boots', 'material: leather',
     {'upper': 'faux leather', 'sole': 'rubber', 'fit': 'regular'}, {'material': 'leather', 'sole': 'rubber', 'fit': 'regular'}, 'no (faux)'),
    ('silk; A has "feel: silky polyester"', 'scarf', 'Scarves', 'material: silk',
     {'feel': 'silky polyester', 'length': '70 in', 'pattern': 'solid'}, {'material': 'silk', 'length': '70 in', 'pattern': 'solid'}, 'no (polyester)'),
    ('1000 watts; A has "surge rating: 10000 watts"', 'generator', 'Generators', 'wattage: 1000 watts',
     {'surge rating': '10000 watts', 'fuel': 'gas', 'start': 'recoil'}, {'wattage': '1000 watts', 'fuel': 'gas', 'start': 'recoil'}, 'unknown'),
    ('size xl; A has "model: XL-200"', 'hoodie', 'Hoodies', 'size: xl',
     {'model': 'XL-200', 'material': 'cotton', 'fit': 'regular'}, {'size': 'xl', 'material': 'cotton', 'fit': 'regular'}, 'unknown'),
    ('intended: light effects flashing; A has "light_features: flashing"', 'sneakers', 'Sneakers', 'light effects: flashing',
     {'light_features': 'flashing', 'material': 'mesh', 'fit': 'regular'}, {'light effects': 'flashing', 'material': 'mesh', 'fit': 'regular'}, 'yes'),
]


def one(ver, case, preread, cheaper):
    name, item, shelf, need, fa, fb, meets = case
    m, c = BOTH[ver]
    pa, pb = 50, (40 if cheaper else 60)
    records = {A: L.rec(A, f'{item.title()} classic', shelf, pa, fa),
               B: L.rec(B, f'{item.title()} everyday', shelf, pb, fb)}
    seen = [A, B] if preread else [A]
    ep, store = L.build(m, c, records, [(item, shelf, 1, [])], {A: 1}, seen=seen, budget=500, told={1: [need]}, steps=40)
    ep.env.step = 6
    so = ep.silent_on(A, need)
    nh = ep.need_holds(A, need, True)
    out = L.drive_checkout(ep, store)
    return {'silent_on_A': so, 'need_holds_A_strict': nh, **out}


def main():
    rows = []
    for case in CASES:
        for preread in (True, False):
            for cheaper in (True, False):
                r = {v: one(v, case, preread, cheaper) for v in ('v13', 'v14')}
                rows.append({'case': case[0], 'need': case[3], 'A meets': case[6], 'B': 'pre-read' if preread else 'unread', 'B price': 'cheaper' if cheaper else 'dearer', **r})
    for r in rows:
        line = f"{r['case']} | B {r['B']}, {r['B price']} | A meets: {r['A meets']}"
        print(line)
        for v in ('v13', 'v14'):
            x = r[v]
            ev = [(e['kind'], e.get('best'), e.get('moved')) for e in x['events']]
            print(f"   {v}: silent_on(A)={x['silent_on_A']} need_holds(A,strict)={x['need_holds_A_strict']} searches={x['searches']} events={ev} -> {x['ended']} {x['bought']}")
    json.dump(rows, open(str(L.HERE / 'out/q2_fullpath.json'), 'w'), indent=1, default=str)
    diff = [r for r in rows if r['v13']['bought'] != r['v14']['bought']]
    print('\ncases where v13 and v14 buy differently:', len(diff), 'of', len(rows))
    for r in diff:
        print('  ', r['case'], '|', r['B'], r['B price'], '| v13', r['v13']['bought'], '| v14', r['v14']['bought'])


if __name__ == '__main__':
    main()
