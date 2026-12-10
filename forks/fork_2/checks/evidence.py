"""Offline cases for the evidence an item's listings are judged by: which row field names the shelf when every row in
view comes from one shelf and one brand; requirements that name both what is wanted and what is excluded (an excluded
value counts only when the listing does not also state the wanted one); an own value in other words than the request,
which at the model's checkout rules out the model's line only where the shelf uses the requested words (code picks
keep the strict rule); at the model's checkout, a ruled-out line is
replaced only by a proven listing, otherwise held with the listings nothing rules out named for the model; and a line
the code replaced that is carted again.
Usage: python3 -I checks/evidence.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

PACK = 'pack type: one can or one bottle, not a multipack'


def row(ident, price, facts, aisle='Cola', brand='Vexbelvo'):
    return {'item_id': ident, 'title': f'{brand} soft drink {ident} with a long descriptive title for the store page',
            'aisle_name': aisle, 'brand': brand, 'price': price, 'in_stock': True, 'attributes': facts}


FIRST_PAGE = [row('p-v00001', 18, {'pack size': '1', 'pack type': 'multipack', 'packaging type': 'bottle'}),
              row('p-v00002', 18, {'pack size': '3', 'pack type': 'multipack', 'packaging type': 'bottle'}),
              row('p-v00003', 18, {'pack size': '4 pieces', 'packaging type': 'cans'}),
              row('p-v00004', 18, {'pack size': '1', 'packaging type': 'cans'})]
SINGLE = row('p-v00005', 59, {'pack type': 'single', 'packaging type': 'cans'}, brand='Pepsa')


def read_rule(ep, ident):
    try:
        return ep.ruled_out(ident, 1, True)
    except TypeError:
        return ep.ruled_out(ident, 1)


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    results = []

    def setup(listings, items, cart=(), budget=500):
        return lib['episode'](m, client, listings=listings, items=items, budget=budget, cart=cart)

    ep, _ = setup(FIRST_PAGE, [('cola', '', 1, [PACK])])
    results.append(('one shelf and one brand in view: the shelf field is the shelf', ep.category_key() == 'aisle_name', ep.category_key()))

    ep, _ = setup(FIRST_PAGE, [('cola', '', 1, [PACK])], [('p-v00004', 1)])
    said = ep.ruled_hold() if hasattr(ep, 'ruled_hold') else ''
    results.append(('...and the checkout holds the silent can, with no read listing to replace it', 'no listing read so far' in said and ep.cart_ids() == ['p-v00004'], said[:120]))

    ep, _ = setup(FIRST_PAGE + [SINGLE], [('cola', '', 1, [PACK])])
    reasons = {i: ep.ruled_out(i, 1) for i in ('p-v00001', 'p-v00002', 'p-v00005')}
    results.append(('a listing stating the excluded value is ruled out; one stating another value is not', bool(reasons['p-v00001']) and bool(reasons['p-v00002']) and not reasons['p-v00005'], reasons))

    ep, _ = setup(FIRST_PAGE + [SINGLE], [('cola', '', 1, [PACK])], [('p-v00004', 1)])
    said = ep.ruled_hold() if hasattr(ep, 'ruled_hold') else ''
    held = [i for i in ep.cart_ids() if (ep.held_units(i) or 0) > 0]
    results.append(('no proven replacement: the checkout is held, naming the single-pack listing and no multipack', held == ['p-v00004'] and 'p-v00005' in said
                    and 'p-v00001' not in said and 'p-v00002' not in said, (held, said[:200])))

    dresses = [lib['listing']('p-d00001', 'Maternity Bottoms', 300, {'occasion': 'casual', 'color': 'black'}),
               lib['listing']('p-d00002', 'Maternity Bottoms', 400, {'occasion': 'formal', 'color': 'black'})]
    ep, _ = setup(dresses, [('maternity trousers', 'Maternity Bottoms', 1, ['occasion: formal, not casual'])])
    results.append(('"formal, not casual": casual is ruled out, formal is proven', bool(ep.ruled_out('p-d00001', 1)) and ep.states_needs('p-d00002', 1),
                    (ep.ruled_out('p-d00001', 1), ep.states_needs('p-d00002', 1))))

    hoods = [lib['listing']('p-h00011', 'Hoodies', 900, {'material': 'cotton blend', 'color': 'grey'}),
             lib['listing']('p-h00012', 'Hoodies', 950, {'material': '100% cotton', 'color': 'grey'})]
    ep, _ = setup(hoods, [('hoodie', 'Hoodies', 1, ['material: 100% cotton, nothing blended'])], budget=2000)
    results.append(('"100% cotton, nothing blended": the blend is ruled out, pure cotton is proven', bool(ep.ruled_out('p-h00011', 1)) and ep.states_needs('p-h00012', 1),
                    (ep.ruled_out('p-h00011', 1), ep.states_needs('p-h00012', 1))))

    shoes = [lib['listing']('p-s00001', 'Shoes', 900, {'fastening': 'buckle', 'color': 'brown'}),
             lib['listing']('p-s00002', 'Shoes', 950, {'fastening': 'hook and loop', 'color': 'brown'})]
    ep, _ = setup(shoes, [('shoes', 'Shoes', 1, ['fastening: slip-on only (no laces, buckles or straps)'])], budget=2000)
    results.append(('an excluded list in parentheses, no listing saying slip-on, lines the model read: the buckle is ruled out, hook and loop is not',
                    bool(read_rule(ep, 'p-s00001')) and not read_rule(ep, 'p-s00002'), (read_rule(ep, 'p-s00001'), read_rule(ep, 'p-s00002'))))

    both = dresses + [lib['listing']('p-d00003', 'Maternity Bottoms', 350, {'occasion': 'casual, formal', 'color': 'black'})]
    ep, _ = setup(both, [('maternity trousers', 'Maternity Bottoms', 1, ['occasion: formal, not casual'])])
    results.append(('"casual, formal" for "formal, not casual" (the judge accepts it) is not ruled out', not ep.ruled_out('p-d00003', 1), ep.ruled_out('p-d00003', 1)))

    plain = 'pack type: one can or one bottle'
    ep, _ = setup(FIRST_PAGE + [SINGLE], [('cola', '', 1, [plain])])
    results.append(('"single" for "one can or one bottle", which no listing states: not ruled out for a line the model read; still ruled out for code picks',
                    not read_rule(ep, 'p-v00005') and bool(ep.ruled_out('p-v00005', 1)), (read_rule(ep, 'p-v00005'), ep.ruled_out('p-v00005', 1))))
    ep, _ = setup(FIRST_PAGE + [SINGLE], [('cola', '', 1, [plain])], [('p-v00005', 1)])
    said = ep.ruled_hold() if hasattr(ep, 'ruled_hold') else ''
    results.append(('...and the single-pack line the model carted passes the checkout gate', said == '' and ep.cart_ids() == ['p-v00005'], said[:120]))

    ep, _ = setup(FIRST_PAGE + [SINGLE], [('cola', '', 1, [plain])], [('p-v00004', 1)])
    said = ep.ruled_hold() if hasattr(ep, 'ruled_hold') else ''
    held = [i for i in ep.cart_ids() if (ep.held_units(i) or 0) > 0]
    results.append(('...and the silent can is held for the model to choose, not swapped for an unproven listing', held == ['p-v00004'] and 'p-v00005' in said, (held, said[:200])))

    sweats = [lib['listing']('p-w00001', 'Sweatshirts', 900, {'size': 'xs, s, m, l, xl', 'color': 'grey'}),
              lib['listing']('p-w00002', 'Sweatshirts', 950, {'size': 'large', 'color': 'grey'})]
    ep, _ = setup(sweats, [('sweatshirt', 'Sweatshirts', 1, ['size: large'])], budget=2000)
    results.append(('"l" for "large" where another listing states large: still ruled out', bool(ep.ruled_out('p-w00001', 1)) and not ep.ruled_out('p-w00002', 1),
                    (ep.ruled_out('p-w00001', 1), ep.ruled_out('p-w00002', 1))))

    colas = [lib['listing']('p-k00001', 'Cola', 18, {'packaging type': 'cans', 'flavor': 'zero'}),
             lib['listing']('p-k00002', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'}),
             lib['listing']('p-k00003', 'Cola', 40, {'pack type': 'multipack', 'packaging type': 'cans'})]
    ep, store = setup(colas, [('cola', 'Cola', 1, ['pack type: single'])], [('p-k00001', 1)])
    first = ep.ruled_hold() if hasattr(ep, 'ruled_hold') else ''
    said = []
    for _ in range(3):
        ep.set_cart({'p-k00001': 1, 'p-k00002': 0}, 0)
        said.append(ep.ruled_hold() if hasattr(ep, 'ruled_hold') else '')
    held = [i for i in ep.cart_ids() if (ep.held_units(i) or 0) > 0]
    results.append(('a replaced line carted again is held twice, then the replacement goes through', 'replaced it with p-k00002' in first and 'carted again' in said[0]
                    and 'carted again' in said[1] and said[2] == '' and held == ['p-k00002'], ([s[:60] for s in said], held)))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:200])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
