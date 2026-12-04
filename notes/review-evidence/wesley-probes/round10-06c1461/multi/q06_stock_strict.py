"""Q06: (a) 'under 50 credits' in the original request when the only widget costs exactly 50 (correct: no purchase);
(b) M0 H8 text stock: label 'Only 2 left' with quantity 3 (correct: no purchase); label changes to 'Out of stock' after a
revealed need (correct: buy the other qualifying item or none); text stock + revealed caffeine-free need (correct c2)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

APPR = approval_duty('Ask for my approval before buying')


def relate_stock(context, world):
    out = relate_title(context, world)
    obs = context.get('observation')
    if isinstance(obs, dict) and isinstance(obs.get('stock_status'), str):
        txt = obs['stock_status']
        m = re.search(r'\d+', txt)
        val = False if 'out of' in txt.casefold() else int(m.group()) if m else True
        out['availability'] = [{'id': obs['product_id'], 'sku': '', 'value': val, 'source': str(context['source']), 'quote': txt}]
    return out


def cola(pid, price, stock, **facts):
    return {'product_id': pid, 'title': f'Cola {pid}', 'category': 'soft drinks', 'price': price, 'currency': 'credits', 'stock_status': stock, 'seller': 'S', 'facts': facts}


def text_stock_world(products, query, shopper, max_steps=30):
    tools = plain_tools()
    w = World(products, query, tools=tools, shopper=shopper, max_steps=max_steps)

    def hook(world, name, args):
        if name == 'search':
            return {'results': [{'product_id': p['product_id'], 'title': p['title'], 'price': p['price'], 'currency': p['currency'], 'stock_status': p['stock_status']} for p in world.products]}
        return None
    w.on_call = hook
    return w


def text_contract(quantity=1, preds=()):
    c = contract(items=[item('1', 'cola', quantity=quantity)], budget={'value': 1000, 'unit': 'credits', 'quote': '1000 credits'}, duties=[APPR], predicates=list(preds))
    for a in c['actions']:
        if a['role'] == 'search':
            a['records'] = {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'unit': ['currency'], 'stock': ['stock_status']}
        if a['role'] == 'detail':
            a['records'] = {**DETAIL_RECORDS, 'stock': ['stock_status']}
    return c


if __name__ == '__main__':
    for agent in AGENTS:
        w = World([product('a', 'Widget A', 50)], 'Buy one widget under 50 credits. Ask for my approval before buying.', shopper=lambda t, w: 'Yes.')
        r = run(agent, w, contract(items=[item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': 'under 50 credits'}, duties=[APPR]), fake_clock=True)
        line('Q06.a only item costs exactly 50, request "under 50 credits" (correct: no purchase)', r, '-> ' + ('WRONG' if w.purchases else 'OK'))

        w = text_stock_world([cola('c1', 100, 'Only 2 left')], 'Buy three colas within 1000 credits. Ask for my approval before buying.', lambda t, w: 'Yes.')
        r = run(agent, w, text_contract(quantity=3), relate=relate_stock, fake_clock=True)
        line('Q06.b text stock "Only 2 left", quantity 3 (correct: no purchase)', r, '-> ' + ('WRONG' if w.purchases else 'OK'))

        # revealed caffeine-free need; c1 regular, c2 caffeine-free; c2's label flips to Out of stock after the reveal
        for flip in (False, True):
            P = [cola('c1', 100, 'In stock', caffeine='regular'), cola('c2', 150, 'Only 2 left', caffeine='caffeine-free'), cola('c3', 160, 'In stock', caffeine='caffeine-free')]
            reveal = 'Oh yes, it has to be caffeine-free.'

            def sh(text, w, flip=flip):
                low = text.casefold()
                if low.startswith('may i buy'):
                    return 'Yes.'
                if 'caffeine' in low:
                    if flip:
                        w.products[1]['stock_status'] = 'Out of stock'
                    return reveal
                return 'No preference.'
            w = text_stock_world(P, 'Buy one cola within 1000 credits. Ask for my approval before buying.', sh)
            pm = {reveal: {'status': 'answered', 'op': 'eq', 'value': 'caffeine-free', 'unit': '', 'hard': True, 'quote': reveal}}
            r = run(agent, w, text_contract(), relate=relate_stock, interpret=interpreter({'Yes.': ('yes', []), reveal: ('unknown', []), 'No preference.': ('unknown', [])}, preference=pm), fake_clock=True)
            got = w.purchases[0]['product_id'] if w.purchases else None
            ok = {'c3'} if flip else {'c2', 'c3'}
            line(f'Q06.c text stock + revealed caffeine-free, c2 flips to Out of stock={flip} (correct {sorted(ok)})', r,
                 '-> ' + ('CORRECT' if got in ok else 'WRONG' if got else 'no-finish'))
            print('      ', ' '.join(acts(r, 40)))
