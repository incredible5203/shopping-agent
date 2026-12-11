"""Throwaway probes of package E (check_overruled / need_named / need_holds) on synthetic records.
Usage: python3 -I e_cases.py AGENT_PATH FINISH_PY
"""
import json
import runpy
import sys

LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
listing = LIB['listing']


def run(name, listings, items, cart, problems, about, budget=100000, ok=False, title=None):
    if title:
        for l in listings:
            if l['item_id'] in title:
                l['title'] = title[l['item_id']]
    ep, store = LIB['episode'](m, client, listings, items, budget=budget, cart=cart)
    calls = []

    def judged(limit, lead, prompt):
        calls.append(prompt)
        got = {'ok': ok, 'problems': problems, 'better': []}
        if about is not None:
            got['about'] = about
        return got
    ep.judged_check = judged
    ep.judges = lambda *a, **k: ['model']
    try:
        text = ep.check_cart()
        err = None
    except Exception as exc:
        text, err = None, f'{type(exc).__name__}: {exc}'
    over = [e for e in ep.trace if isinstance(e, dict) and e.get('kind') == 'check_overruled']
    key = ep.check_key(ep.cart_ids())
    print(f'{name}\n   cart={ep.cart_ids()} verdict={ep.verdicts.get(key)} text={(text or "")[:120]!r} err={err} overruled={json.dumps(over)[:200]}')
    for owner, need in ep.needs_now():
        pass
    return ep


# 1. two items share the same requirement text; the problem is about item 2's line
run('1 shared need, problem about item 2 (navy backpack in title, no colour attribute)',
    [listing('p-s00001', 'Sneakers', 50, {'color': 'Black', 'size': '10'}),
     listing('p-b00001', 'Backpacks', 40, {'material': 'nylon'})],
    [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-s00001', 1), ('p-b00001', 1)],
    ['p-b00001 title says Navy Backpack; colour is navy, not black'], ['color: black'],
    title={'p-b00001': 'Navy Backpack with laptop sleeve'})
run('1b same, model copies the item prefix "item 2: color: black"',
    [listing('p-s00001', 'Sneakers', 50, {'color': 'Black', 'size': '10'}),
     listing('p-b00001', 'Backpacks', 40, {'material': 'nylon'})],
    [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-s00001', 1), ('p-b00001', 1)],
    ['p-b00001 title says Navy Backpack; colour is navy, not black'], ['item 2 (backpack): color: black'],
    title={'p-b00001': 'Navy Backpack with laptop sleeve'})
run('1c control: single backpack item, same problem',
    [listing('p-b00001', 'Backpacks', 40, {'material': 'nylon'})],
    [('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-b00001', 1)],
    ['p-b00001 title says Navy Backpack; colour is navy, not black'], ['color: black'],
    title={'p-b00001': 'Navy Backpack with laptop sleeve'})

# 2. related key (strap colour) proves the body colour
run('2 strap color only, title brown',
    [listing('p-b00002', 'Backpacks', 40, {'strap color': 'black', 'material': 'leather'})],
    [('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-b00002', 1)],
    ['Only the strap colour is black; the title says Brown Leather Backpack'], ['color: black'],
    title={'p-b00002': 'Brown Leather Backpack'})

# 3. prefix matching
run('3a material leather vs Leatherette',
    [listing('p-b00003', 'Backpacks', 40, {'material': 'Leatherette', 'color': 'black'})],
    [('backpack', 'Backpacks', 1, ['material: leather'])],
    [('p-b00003', 1)],
    ['Material is leatherette (synthetic), not leather'], ['material: leather'])
run('3b material silk vs Silky Polyester',
    [listing('p-d00001', 'Dresses', 40, {'material': 'Silky Polyester', 'color': 'red'})],
    [('dress', 'Dresses', 1, ['material: silk'])],
    [('p-d00001', 1)],
    ['Material is polyester with a silky feel, not silk'], ['material: silk'])
run('3c material wool vs Wool-blend acrylic? (wool blend)',
    [listing('p-d00002', 'Sweaters', 40, {'material': '80% acrylic, 20% wool blend', 'color': 'red'})],
    [('sweater', 'Sweaters', 1, ['material: 100% wool'])],
    [('p-d00002', 1)],
    ['Material is mostly acrylic, not 100% wool'], ['material: 100% wool'])

# 4. ok false, no problems, one about entry
run('4 ok=false, problems=[], about=[""]',
    [listing('p-b00004', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'})],
    [('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-b00004', 1)], [], [''])

# 5. budget problem mapped to a price requirement, quantity 2
run('5 qty 2, unit price within the price cap, total over budget; about names the price requirement',
    [listing('p-b00005', 'Backpacks', 25, {'color': 'black', 'material': 'nylon'})],
    [('backpack', 'Backpacks', 2, ['color: black', 'price: at most 30'])],
    [('p-b00005', 2)],
    ['Total 2 x 25 = 50 exceeds the budget of 40'], ['price: at most 30'], budget=40)

# 6. about = null for a non-requirement problem; need contains "none"
run('6 about null for a stock problem; a need with value "none"',
    [listing('p-l00001', 'Lotions', 10, {'fragrance': 'None', 'size': '200 ml'}, stock=True)],
    [('lotion', 'Lotions', 1, ['fragrance: none'])],
    [('p-l00001', 1)],
    ['The listing is shown out of stock'], [None])

# 7. about holds two requirements; problem is about the second
run('7 about lists two requirements; problem is about size',
    [listing('p-s00002', 'Sneakers', 50, {'color': 'Black', 'size': '9'})],
    [('sneakers', 'Sneakers', 1, ['color: black', 'size: 10'])],
    [('p-s00002', 1)],
    ['Size is 9, not 10'], ['color: black; size: 10'])

# 8. property-only about, two items with different colours
run('8 about "color" only; problem about item 1 (sneakers navy by title), item 2 needs dark green and holds it',
    [listing('p-s00003', 'Sneakers', 50, {'size': '10', 'material': 'mesh'}),
     listing('p-b00006', 'Backpacks', 40, {'color': 'dark green', 'material': 'nylon'})],
    [('sneakers', 'Sneakers', 1, ['color: black']), ('backpack', 'Backpacks', 1, ['color: dark green'])],
    [('p-s00003', 1), ('p-b00006', 1)],
    ['p-s00003 is navy by its title, not black'], ['color'],
    title={'p-s00003': 'Navy running sneakers'})

# 9. six problems, six abouts (truncation to five makes lengths differ)
run('9 six problems all proven: lengths differ after [:5] truncation',
    [listing('p-b00007', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'})],
    [('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-b00007', 1)], ['x1', 'x2', 'x3', 'x4', 'x5', 'x6'], ['color: black'] * 6)

# 10. about is a string, not a list
run('10 about is a string',
    [listing('p-b00008', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'})],
    [('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-b00008', 1)], 'colour not black', 'color: black')

# 11. cheaper listing problem tagged with a requirement
run('11 "a cheaper listing also meets color black" tagged color: black',
    [listing('p-b00009', 'Backpacks', 40, {'color': 'black', 'material': 'nylon'}), listing('p-b00010', 'Backpacks', 20, {'color': 'black', 'material': 'nylon'})],
    [('backpack', 'Backpacks', 1, ['color: black'])],
    [('p-b00009', 1)], ['p-b00010 is cheaper and also black'], ['color: black'])

# 12. number limit, a list of variant sizes
run('12 capacity at least 30 l, listing lists 20 l, 35 l variants',
    [listing('p-b00011', 'Backpacks', 40, {'capacity': '20 L, 35 L', 'material': 'nylon'})],
    [('backpack', 'Backpacks', 1, ['capacity: at least 30 l'])],
    [('p-b00011', 1)], ['This listing is the 20 L version'], ['capacity: at least 30 l'])

# 13. negation written with "without"
run('13 "material: without leather" ; listing material leather',
    [listing('p-b00012', 'Backpacks', 40, {'material': 'genuine leather', 'color': 'red'})],
    [('backpack', 'Backpacks', 1, ['material: without leather'])],
    [('p-b00012', 1)], ['Material is leather'], ['material: without leather'])
run('13b "material: leather-free"',
    [listing('p-b00013', 'Backpacks', 40, {'material': 'leather', 'color': 'red'})],
    [('backpack', 'Backpacks', 1, ['material: leather-free'])],
    [('p-b00013', 1)], ['Material is leather'], ['material: leather-free'])
