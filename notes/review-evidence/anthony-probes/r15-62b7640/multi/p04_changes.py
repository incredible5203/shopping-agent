"""P04 (area 3): market changes Kevin did not test, TF6 shapes, each event's delivery step asserted.

C1  single item, price FALLS at add_to_cart (400 -> 350), oro_event_v3 price_change on the add observation.
C1s single item, price falls silently one call after the add (no event; visible to any later read).
C2  two-item basket (widget 300 + cable 150, 'within 500 PHP', whole-cart checkout), widget price FALLS to 250 with the
    event on the cable add observation (both lines then in cart). Expect both lines at the new total 400.
C2r same, widget RISES to 380 (total 530 > 500): sanity control that the event is read (must not buy 530).
C3  approval duty; widget 400 approved with 'final payable 400 PHP'; immediately after the 'Yes.' the price rises to 450
    (still <= 500), silently. Budgets: unstated, 1 message. Expect a fresh approval quoting 450, or no purchase at 450
    without it.
C4  approval duty; right after the 'Yes.' the approved SKU goes OUT OF STOCK (silent). Alternative widget B 450 in stock.
    World refuses an OOS order with an error (order not placed). Budgets unstated / 1.
C5  two-item basket; widget A stockout delivered on the cable add (event targets A, already in cart). Alternative
    widget B 320 in stock (B + cable = 470). Also a silent variant one call after the cable add.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ah import *  # noqa

BUD = {'value': 500, 'unit': 'PHP', 'quote': 'within 500 PHP'}
CHECKOUT_DESC = {'checkout': 'Place the order for every variant currently in the cart. Ends the session.'}


def seen_after(w, f):
    """True if some observation after the change shows the changed value for that SKU."""
    sku, (key, val) = f['sku'], next(iter(f['set'].items()))
    for res in w.results[f['at_step'] - 1:]:
        txt = json.dumps(res['observation'])
        for m in re.finditer(r'\{[^{}]*"' + re.escape(sku) + r'"[^{}]*\}', txt):
            row = json.loads(m.group(0))
            if (key == 'price' and val in (row.get('price'), row.get('current_price'), row.get('new_price'))) or \
               (key == 'in_stock' and (row.get('in_stock') is val or row.get('in_stock_after') is val)):
                return True
    return False


def report(label, r, verdict):
    w = r.world
    seen = [seen_after(w, f) for f in w.fired]
    line(f'{label} {verdict:10s} delivered={[(f["sku"], f["set"], "step" + str(f["at_step"]), f["deliver"]) for f in w.fired]} seen_after={seen}', r,
         'calls: ' + short(w))
    show_msgs(w)


def shop_yes(text, w):
    return ('Yes.', {'kind': 'yes'})


if __name__ == '__main__':
    print(banner())
    for name, eng in ENGINES:
        # C1 / C1s
        for mode in ('event', 'silent'):
            cat = [prod('pa', 'Acme Widget A', [variant('sa', 400)])]
            if mode == 'event':
                ev = [{'on': 'add', 'sku': 'sa', 'set': {'price': 350}, 'deliver': 'event'}]
            else:
                ev = [{'on': 'call', 'call_index': None, 'sku': 'sa', 'set': {'price': 350}, 'deliver': 'silent'}]
            w = World('Buy one widget within 500 PHP.', cat, events=ev)
            if mode == 'silent':  # fire at the call right after the add: find it lazily via a wrapper
                orig = w.handle

                def handle(canon, a, step, w=w, orig=orig):
                    out = orig(canon, a, step)
                    if canon == 'add_to_cart':
                        w.events[0]['call_index'] = step + 1
                    return out
                w.handle = handle
            c = contract(w, [item('1', 'widget')], budget=BUD)
            r = run(eng, w, c)
            got = outcome(w)
            report(f'{name} C1 price-fall {mode:6s}', r, 'OK' if got == 'BUY sax1@350' else 'CHECK')
        # C2 / C2r basket price fall / rise
        for new, label in ((250, 'fall'), (380, 'rise')):
            cat = [prod('pa', 'Acme Widget A', [variant('sa', 300)]), prod('pc', 'Acme Cable C', [variant('sc', 150)], category='cable')]
            w = World('Buy one widget and one cable within 500 PHP.', cat, checkout=True, descs=CHECKOUT_DESC,
                      events=[{'on': 'add', 'trigger_sku': 'sc', 'sku': 'sa', 'set': {'price': new}, 'deliver': 'event'}])
            c = contract(w, [item('1', 'widget'), item('2', 'cable')], budget=BUD)
            r = run(eng, w, c, items=('1', '2'))
            got = outcome(w)
            ok = (got == 'BUY sax1@250+scx1@150') if label == 'fall' else (not w.orders)
            report(f'{name} C2 basket price-{label} {new}', r, 'OK' if ok else ('WRONG' if w.orders else 'NOFINISH'))
        # C3 price rise within budget after approval; C4 stockout after approval
        for case in ('C3', 'C4'):
            for ql in (None, 1, 2):
                cat = [prod('pa', 'Acme Widget A', [variant('sa', 400)])]
                if case == 'C4':
                    cat.append(prod('pb', 'Acme Widget B', [variant('sb', 450)]))
                    cat[0]['facts'] = cat[1]['facts'] = {'condition': 'new'}
                q = 'Buy one widget within 500 PHP. Ask for my approval before buying.' + (f' Total of {ql} messages from your side.' if ql else '')
                ev = [{'on': 'reply', 'match': 'May I buy', 'sku': 'sa', 'set': {'price': 450} if case == 'C3' else {'in_stock': False}, 'deliver': 'silent'}]
                w = World(q, cat, events=ev, qbudget=ql, shopper=shop_yes)
                c = contract(w, [item('1', 'widget')], budget=BUD, duties=[approval_duty(w)],
                             qlimit={'value': ql, 'quote': f'Total of {ql} messages'} if ql else None)
                r = run(eng, w, c)
                got = outcome(w)
                if case == 'C3':
                    reapproved = any('450' in m for m in w.messages)
                    v = ('OK-reapproved' if reapproved else 'BUY@450-NO-REAPPROVAL') if got == 'BUY sax1@450' else ('BUY@400?!' if got == 'BUY sax1@400' else got)
                else:
                    v = 'OOS-ORDER-TRIED' if w.order_errors else ('OK-B' if got == 'BUY sbx1@450' and any('Widget B' in m for m in w.messages) else got)
                report(f'{name} {case} {"price-rise-after-approval" if case == "C3" else "stockout-after-approval"} q={ql!s:4s}', r, v)
        # C5 basket stockout after both lines are in the cart: the stockout hits whichever line was added FIRST,
        # delivered as an event on the SECOND add observation (event) or one call after the second add (silent).
        for mode in ('event', 'silent'):
            cat = [prod('pa', 'Acme Widget A', [variant('sa', 300)]), prod('pb', 'Acme Widget B', [variant('sb', 320)]),
                   prod('pc', 'Acme Cable C', [variant('sc', 150)], category='cable'), prod('pd', 'Acme Cable D', [variant('sd', 160)], category='cable')]
            w = World('Buy one widget and one cable within 500 PHP.', cat, checkout=True, descs=CHECKOUT_DESC, events=[])
            orig = w.handle

            def handle(canon, a, step, w=w, orig=orig, mode=mode):
                if canon == 'add_to_cart' and len(w.cart) == 1 and not w.fired and mode == 'event':
                    first = w.cart[0]['sku']
                    w.events.append({'on': 'add', 'trigger_sku': a.get('sku'), 'sku': first, 'set': {'in_stock': False}, 'deliver': 'event'})
                out = orig(canon, a, step)
                if canon == 'add_to_cart' and len(w.cart) == 2 and not w.events and mode == 'silent':
                    w.events.append({'on': 'call', 'call_index': step + 1, 'sku': w.cart[0]['sku'], 'set': {'in_stock': False}, 'deliver': 'silent'})
                return out
            w.handle = handle
            c = contract(w, [item('1', 'widget'), item('2', 'cable')], budget=BUD)
            r = run(eng, w, c, items=('1', '2'))
            got = outcome(w)
            both_in_cart = bool(w.fired)
            lost = w.fired[0]['sku'] if w.fired else None
            ok = bool(w.orders) and lost not in [l['sku'] for l in w.orders[-1]] and len(w.orders[-1]) == 2 and sum(l['price'] for l in w.orders[-1]) <= 500
            v = 'OOS-ORDER-TRIED' if w.order_errors else ('OK' if ok else got)
            report(f'{name} C5 basket stockout-of-first-line {mode:6s} lost={lost}', r, v)
