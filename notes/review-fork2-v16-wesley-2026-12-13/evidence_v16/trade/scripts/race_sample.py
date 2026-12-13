"""Print one sample (args, observation) per cart and end tool in a race cache, for parser design.
Usage: python3 -I -B race_sample.py CACHE"""
import sys; sys.dont_write_bytecode = True
import pickle, json
CART = {'set_selection', 'addToCart', 'stashToCart', 'setToCart', 'selectionAdd', 'HoldSelection', 'stash_to_basket', 'HoldToBasket', 'hold_item',
        'my_items_summary', 'bagItems', 'listBag', 'bagList', 'itemsBag', 'MyItemsSummary', 'summary_my_items', 'SummaryMyItems'}
d = pickle.load(open(sys.argv[1], 'rb'))
seen = {}
for r in d['runs']:
    for e in r.get('ev') or []:
        t = e[1]
        if t in CART and seen.get(t, 0) < 2:
            seen[t] = seen.get(t, 0) + 1
            print(t, '| args', json.dumps(e[2])[:300], '| obs', json.dumps(e[3])[:500])
