import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
v = sys.argv[1]
m, client = agent(v)
# one item, quantity 2, a per-item ("each") budget of 3000; the listing costs 2000 a unit (4000 for both units)
ls = [L('p-s1', 'Shirts', 2000, {'color': 'blue'})]
for act in ('finish', 'finish_again'):
    ep, st = episode(m, client, ls, [('shirt', 'Shirts', 2, ['color: blue'])], budget=3000, scope='each', steps=12, cart=[('p-s1', 2)])
    try:
        if act == 'finish':
            ep.finish()
        else:
            ep.finish(again=True)
            if not ep.finished: ep.finish()
        err = ''
    except Exception as e:
        err = repr(e)[:200]
    print(f'v{v} {act}: ended={bought(st)} calls={st.calls} {err}')
    for t in kinds(ep, {'basket_invalid', 'cart_rebuilt', 'quantities_mended', 'forced_buy'}):
        print('   ', {k: t[k] for k in t if k != 'reply'})
# two items, each budget 3000 per item; item 1 qty 2 at 2000/unit
ls = [L('p-s1', 'Shirts', 2000, {'color': 'blue'}), L('p-h1', 'Hats', 1000, {'color': 'red'})]
ep, st = episode(m, client, ls, [('shirt', 'Shirts', 2, ['color: blue']), ('hat', 'Hats', 1, ['color: red'])], budget=3000, scope='each', steps=14, cart=[('p-s1', 2), ('p-h1', 1)])
ep.finish()
print(f'v{v} two items finish: ended={bought(st)} calls={st.calls}')
for t in kinds(ep, {'basket_invalid', 'cart_rebuilt', 'quantities_mended'}):
    print('   ', t)
