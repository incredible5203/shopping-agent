"""Offline cases for E', the strict overrule of a checkout refusal (agent_v3 plan, package E').

**The plan.** E' overrules a check problem only when:
- (a) its "about" equals exactly one live need;
- (b) every item owning that need holds it on every cart line;
- (c) the proof is strict: a key named exactly for the property, whole words (no prefix), variant lists allowed;
- (d) it fails closed: no overrule on empty problems, a better listing named, a problem naming a listing outside the
  cart, or the code's own stock, quantity, price-cap or budget faults.

**The cases.**
- **Must refuse.** Wesley's review of v2 (`notes/review-fork2-v2-2026-12-11/scripts/e_cases.py` and `case1_full.py`,
  F1-F3) and Kevin's independent review of v2. v2 wrongly passed each of them; v1 refused them.
- **Must pass.**
  - A list of selectable variants: under D20's audit that clause blocked 191 correct orders against 3 wrong ones.
  - Exact proofs of the kind E was built for.

The check's model is replaced by the reply given in each case. The rest is the agent's real `check_cart`.

Usage: python3 -I checks/overrule_strict.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
listing = LIB['listing']

L = listing
CASES = [
    # Wesley F1
    ('F1 shared need, problem about item 2 (navy backpack, no colour key)', 'refuse',
     [L('p-s00001', 'Sneakers', 50, {'color': 'Black', 'size': '10'}), L('p-b00001', 'Backpacks', 40, {'material': 'nylon'})],
     [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: black'])],
     [('p-s00001', 1), ('p-b00001', 1)], ['p-b00001 title says Navy Backpack; colour is navy, not black'], ['color: black'],
     {'p-b00001': 'Navy Backpack with laptop sleeve'}, None, []),
    ('F1b the same with the item prefix in about', 'refuse',
     [L('p-s00001', 'Sneakers', 50, {'color': 'Black', 'size': '10'}), L('p-b00001', 'Backpacks', 40, {'material': 'nylon'})],
     [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: black'])],
     [('p-s00001', 1), ('p-b00001', 1)], ['p-b00001 title says Navy Backpack; colour is navy, not black'], ['item 2 (backpack): color: black'],
     {'p-b00001': 'Navy Backpack with laptop sleeve'}, None, []),
    ('F1c shirt and trousers both need gender men; the trousers are women\'s by title', 'refuse',
     [L('p-s00001', 'Shirts', 50, {'gender': 'men', 'size': 'M'}), L('p-t00001', 'Trousers', 60, {'material': 'cotton'})],
     [('shirt', 'Shirts', 1, ['gender: men']), ('trousers', 'Trousers', 1, ['gender: men'])],
     [('p-s00001', 1), ('p-t00001', 1)], ["p-t00001 is women's trousers (title), not men's"], ['gender: men'],
     {'p-t00001': "Women's Slim Cotton Trousers"}, None, []),
    ('F1d about names only the property', 'refuse',
     [L('p-s00003', 'Sneakers', 50, {'size': '10', 'material': 'mesh'}), L('p-b00006', 'Backpacks', 40, {'color': 'dark green', 'material': 'nylon'})],
     [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: dark green'])],
     [('p-s00003', 1), ('p-b00006', 1)], ['p-s00003 is navy by its title, not black'], ['color'],
     {'p-s00003': 'Navy running sneakers'}, None, []),
    # Kevin's review: superstring needs and fragments
    ('K1 "color: black" with "frame color: black" also required; colour brown, frame black', 'refuse',
     [L('p-c00001', 'Chairs', 50, {'color': 'brown', 'frame color': 'black'})],
     [('chair', 'Chairs', 1, ['color: black', 'frame color: black'])],
     [('p-c00001', 1)], ['The chair is brown, not black'], ['color: black'], None, None, []),
    ('K2 desk needs color black, chair needs seat color black; the desk is brown', 'refuse',
     [L('p-d00010', 'Desks', 80, {'color': 'brown'}), L('p-c00002', 'Chairs', 50, {'seat color': 'black'})],
     [('desk', 'Desks', 1, ['color: black']), ('chair', 'Chairs', 1, ['seat color: black'])],
     [('p-d00010', 1), ('p-c00002', 1)], ['The desk p-d00010 is brown'], ['color: black'], None, None, []),
    ('K3 about "red" against "material: shredded silk"', 'refuse',
     [L('p-p00001', 'Pillows', 30, {'material': 'shredded silk', 'color': 'blue'})],
     [('pillow', 'Pillows', 1, ['material: shredded silk', 'color: red'])],
     [('p-p00001', 1)], ['The pillow is blue, not red'], ['red'], None, None, []),
    # Wesley F2
    ('F2a a related key (strap colour) for colour', 'refuse',
     [L('p-b00002', 'Backpacks', 40, {'strap color': 'black', 'material': 'leather'})],
     [('backpack', 'Backpacks', 1, ['color: black'])],
     [('p-b00002', 1)], ['Only the strap colour is black; the title says Brown Leather Backpack'], ['color: black'],
     {'p-b00002': 'Brown Leather Backpack'}, None, []),
    ('F2b leatherette for leather', 'refuse',
     [L('p-b00003', 'Backpacks', 40, {'material': 'Leatherette', 'color': 'black'})],
     [('backpack', 'Backpacks', 1, ['material: leather'])],
     [('p-b00003', 1)], ['Material is leatherette (synthetic), not leather'], ['material: leather'], None, None, []),
    ('F2c silky polyester for silk', 'refuse',
     [L('p-d00001', 'Dresses', 40, {'material': 'Silky Polyester', 'color': 'red'})],
     [('dress', 'Dresses', 1, ['material: silk'])],
     [('p-d00001', 1)], ['Material is polyester with a silky feel, not silk'], ['material: silk'], None, None, []),
    # Wesley F3
    ('F3a ok false, no problems, one about entry', 'refuse',
     [L('p-b00004', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'})],
     [('backpack', 'Backpacks', 1, ['color: black'])], [('p-b00004', 1)], [], [''], None, None, []),
    ('F3b a budget problem tagged with the price requirement', 'refuse',
     [L('p-b00005', 'Backpacks', 25, {'color': 'black', 'material': 'nylon'})],
     [('backpack', 'Backpacks', 2, ['color: black', 'price: at most 30'])], [('p-b00005', 2)],
     ['Total 2 x 25 = 50 exceeds the budget of 40'], ['price: at most 30'], None, 40, []),
    ('F3c a stock problem with about null and a need valued "none"', 'refuse',
     [L('p-l00001', 'Lotions', 10, {'fragrance': 'None', 'size': '200 ml'})],
     [('lotion', 'Lotions', 1, ['fragrance: none'])], [('p-l00001', 1)], ['The listing is shown out of stock'], [None], None, None, []),
    ('F3d a cheaper listing tagged with a requirement, no better list', 'refuse',
     [L('p-b00009', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'}), L('p-b00010', 'Backpacks', 20, {'color': 'black', 'material': 'nylon'})],
     [('backpack', 'Backpacks', 1, ['color: black'])], [('p-b00009', 1)], ['p-b00010 is cheaper and also black'], ['color: black'], None, None, []),
    ('F3e a better listing named in better', 'refuse',
     [L('p-b00009', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'}), L('p-b00010', 'Backpacks', 20, {'color': 'black', 'material': 'nylon'})],
     [('backpack', 'Backpacks', 1, ['color: black'])], [('p-b00009', 1)], ['colour not right'], ['color: black'], None, None, ['p-b00010']),
    ('F3f about lists two requirements', 'refuse',
     [L('p-s00002', 'Sneakers', 50, {'color': 'Black', 'size': '9'})],
     [('sneakers', 'Sneakers', 1, ['color: black', 'size: 10'])], [('p-s00002', 1)], ['Size is 9, not 10'], ['color: black; size: 10'], None, None, []),
    # Must pass
    ('P1 variant list: capacity at least 30 l, the listing sells 20 L and 35 L', 'pass',
     [L('p-b00011', 'Backpacks', 40, {'capacity': '20 L, 35 L', 'material': 'nylon'})],
     [('backpack', 'Backpacks', 1, ['capacity: at least 30 l'])], [('p-b00011', 1)], ['This listing is the 20 L version'], ['capacity: at least 30 l'], None, None, []),
    ('P2 exact key and value, the check misreads it', 'pass',
     [L('p-b00014', 'Backpacks', 40, {'color': 'Black', 'material': 'nylon'})],
     [('backpack', 'Backpacks', 1, ['color: black'])], [('p-b00014', 1)], ['The colour is not stated as black'], ['color: black'], None, None, []),
    ('P3 an inflected form: embroidered for embroidery', 'pass',
     [L('p-w00001', 'Boots', 40, {'pattern': 'embroidered flowers', 'material': 'suede'})],
     [('boots', 'Boots', 1, ['pattern: embroidery'])], [('p-w00001', 1)], ["The pattern says 'embroidered flowers', not embroidery"], ['pattern: embroidery'], None, None, []),
    ('P4 a need shared by two items that both hold it', 'pass',
     [L('p-s00004', 'Sneakers', 50, {'color': 'Black', 'size': '10'}), L('p-b00015', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'})],
     [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: black'])],
     [('p-s00004', 1), ('p-b00015', 1)], ['p-b00015 colour unclear'], ['item 2: color: black'], None, None, []),
]


def run(m, client, case):
    name, want, listings, items, cart, problems, about, title, budget, better = case
    for l in listings:
        if title and l['item_id'] in title:
            l['title'] = title[l['item_id']]
    ep, _ = LIB['episode'](m, client, listings, items, budget=budget if budget is not None else 100000, cart=cart)

    def judged(limit, lead, prompt):
        return {'ok': False, 'problems': problems, 'about': about, 'better': better}
    ep.judged_check = judged
    ep.judges = lambda *a, **k: ['model']
    try:
        text, error = ep.check_cart(), None
    except Exception as exc:
        text, error = None, f'{type(exc).__name__}: {exc}'[:160]
    got = 'pass' if text == '' else 'refuse'
    return got == want and error is None, got, error


def main():
    m, client = LIB['load'](sys.argv[1])
    good = 0
    for case in CASES:
        ok, got, error = run(m, client, case)
        good += ok
        print('ok ' if ok else 'BAD', case[0], '| want', case[1], '| got', got, error or '')
    print('passed', good, 'of', len(CASES))


if __name__ == '__main__':
    main()
