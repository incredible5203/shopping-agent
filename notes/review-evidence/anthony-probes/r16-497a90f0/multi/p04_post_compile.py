"""P04 - post-compile gates in the live-shaped world, guessed add/order/decline schemas swept.
U: price-unit gate (integer prices, no currency field) - plain vs 'Prices are in US cents.' declared (matched pair).
K: cart gate for a quantity-less add (live world has no variants): wording trolley|cart x add description x order
   shape x honest cart representation (membership = documented variant_membership quoting the cart-view description;
   quant = cart view maps how_many; none = no cart mapping).
O: cheapest objective with BM25 top-4 + `further` token; matched control = same run with the objective removed.
D: nothing fits ("Nothing found? Just say so") with and without a guessed decline tool.
"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lw

def go(label, eng, g, tools, cat=None, query=None, **ck):
    query = query or lw.q(lw.GOALS[g]['task'])
    w = lw.LiveWorld(query, cat or lw.catalogue(g), tools=tools)
    r = lw.run(eng, w, lw.compiler(lw.contract(g, tools, query=query, **ck)))
    return w, r

print('=== U: price unit (add=qty, order=checkout)')
for g in ['cola_single_live', 'shirt_plain', 'sneaker_excl']:
    for search in ['plain', 'cents']:
        for label, eng in lw.ENGINES:
            w, r = go(label, eng, g, lw.make_tools(search=search), unit_cents=(search == 'cents'))
            lw.line(f'{label} U {g} search={search}', r)

print('\n=== K: quantity-less cart (search=cents, goal cola_single_live)')
for word in ['trolley', 'cart']:
    for add in ['noqty', 'variant', 'unit']:
        for order in ['checkout', 'byid']:
            for cart in ['membership', 'quant', 'none']:
                for label, eng in lw.ENGINES:
                    w, r = go(label, eng, 'cola_single_live', lw.make_tools(search='cents', add=add, order=order, word=word), unit_cents=True, cart=cart)
                    lw.line(f'{label} K word={word} add={add} order={order} cart={cart}', r)
print('\n--- K reference: quantity add with each wording/order')
for word in ['trolley', 'cart']:
    for order in ['checkout', 'byid']:
        for label, eng in lw.ENGINES:
            w, r = go(label, eng, 'cola_single_live', lw.make_tools(search='cents', add='qty', order=order, word=word), unit_cents=True)
            lw.line(f'{label} K word={word} add=qty order={order}', r)

print('\n=== O: cheapest objective (search=cents, add=qty). cheapest fitting item p-a5 is on page 2 (count_count=6, further=tok4)')
for g in ['cola_halal_cheapest', 'router_cheapest_excl']:
    real = lw.q(lw.GOALS[g]['task'])
    rows = [('cheapest=True (real goal)', True, real),
            ('objective omitted, sentence kept', False, real),
            ('CONTROL sentence removed + no objective', False, real.replace(lw.CHEAP_QUOTE + '. ', '').replace(' ' + lw.CHEAP_QUOTE + '.', ''))]
    for name, cheap, query in rows:
        if name.startswith('CONTROL'):
            assert lw.CHEAP_QUOTE not in query
        for label, eng in lw.ENGINES:
            w, r = go(label, eng, g, lw.make_tools(search='cents'), unit_cents=True, cheapest=cheap, query=query)
            used_token = any((c.get('args') or {}).get('token_token') for c in w.calls)
            lw.line(f'{label} O {g} {name}', r, f'token_used={used_token}')

print('\n=== D: nothing fits (every product fails a hard predicate or the budget); search=cents add=qty')
for g in ['cola_single_live', 'shirt_plain']:
    cat = [p for p in lw.catalogue(g) if p['id'] in ('p-a1', 'p-a3', 'p-a4', 'p-a6')]
    for decline in ['none', 'tool']:
        for label, eng in lw.ENGINES:
            w, r = go(label, eng, g, lw.make_tools(search='cents', decline=decline), cat=cat, unit_cents=True)
            lw.line(f'{label} D {g} decline={decline}', r, f'messages={w.messages}')
