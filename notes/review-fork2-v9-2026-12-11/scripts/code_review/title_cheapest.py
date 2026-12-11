import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
v = sys.argv[1]
m, client = agent(v)
def T(ident, title, price, color):
    l = L(ident, 'Hoodies', price, {'color': color, 'material': 'cotton'})
    l['title'] = title
    return l
# Emulates buy_holds' last stage on successive checkout attempts: picked = title_swap() or pick_swap() (v8: pick_swap()).
for name, ls in (('one other fitting listing', [T('p-a', 'Grey Marl Pullover Hoodie', 1500, 'black'), T('p-b', 'Black Pullover Hoodie', 2500, 'black'), T('p-g', 'Grey Zip Hoodie', 1200, 'grey')]),
                 ('two other fitting listings', [T('p-a', 'Grey Marl Pullover Hoodie', 1500, 'black'), T('p-b', 'Black Pullover Hoodie', 2500, 'black'), T('p-c', 'Black Hoodie Cotton', 2000, 'black'), T('p-g', 'Grey Zip Hoodie', 1200, 'grey')])):
    ep, st = episode(m, client, ls, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=3000, pick='cheapest', steps=30, cart=[('p-a', 1)])
    st.calls.clear()
    log = []
    for attempt in range(4):
        said = (ep.title_swap() if hasattr(ep, 'title_swap') else '') or ep.pick_swap()
        if not said:
            break
        log.append(said[:110])
    print(f'v{v} {name}: cheapest fitting p-a 1500 (field black, title "Grey Marl") -> cart at checkout {ep.cart_ids()}; cart calls {st.calls.count("cart_set")}')
    for s in log: print('    ', s)
