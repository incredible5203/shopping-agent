"""Cross each of the six terminal routes with final steps, both tool shapes and local store changes."""
import hashlib
from pathlib import Path
import runpy, json, sys, traceback

checks = Path('forks/fork_2/checks')
lib = runpy.run_path(str(checks / 'v22_cart_dispatch_repair.py'))
F, A, B = lib['STORE'], lib['BLUE'], lib['BASE']['CHEAP']
listing = F['LIB']['listing']
H = F['HOOD']
def observe(ep, store, ident, **new):
    store.listings[ident] = dict(store.listings[ident], **new)
    role = ep.roles['open']
    seen = ep.act(role, {'item_id':ident})['observation']
    ep.observe(role, seen)

def checkout(agent, route, shared, left, case):
    ep, store, sent, attempted, guards = lib['configure'](agent, shared, 34)
    ep.brief['budget_unit'] = 'US cents'
    ep.request = 'Buy one blue cardigan for at most 2000 US cents in total.'
    expected, amount = {A:1}, 1500
    if case.startswith('cap') or case.startswith('edit'):
        store.listings[H] = dict(listing(H, 'Hoodies', 450, {'color':'black'}),title='Black hoodie')
        ep.absorb(store.listings[H])
        if case != 'edit-optional':
            ep.items.append(agent[0].Item('hoodie','Hoodies',1,['color: black']))
            ep.request = 'Buy one blue cardigan and one black hoodie for at most 2000 US cents in total.'
        if case.startswith('edit'):
            store.refuse_writes = [(H,'add')]
            assert not ep.run_cart({A:1,H:1},[],1)
            assert store.calls == [f'{H}=1 refused'], store.calls
            if case == 'edit-required':
                expected = {}
        else:
            assert ep.run_cart({A:1,H:1},[],1) and store.cart_state()['total']==1950
            ep.take_note(['For the cardigan: I can spend at most 1510 US cents.'])
            assert ep.spending_limits['item 1', 'US CENTS']['cap']==1510
            store.listings[A]['price'] = 1510 if case=='cap-exact' else 1511
            store.listings[H]['price'] = 400
            ep.act(ep.roles['cart_view'],{})
            amount = store.cart_state()['total']
            assert amount < 1950
            expected = {A:1,H:1} if case=='cap-exact' else {}
    elif case.startswith('notice') or case.startswith('swap'):
        swap = case.startswith('swap')
        request = ('Ask me to approve the order before buying. Only order if I say yes.'
                   if swap else 'Tell me the total before ordering.')
        answer = 'Yes, proceed.' if swap else ('Cancel the order. Do not buy anything.' if case=='notice-cancel' else 'Thanks.')
        ep.request += ' ' + request
        ep.process = [dict(when='order', step=request, messages=1, reply=swap, conditional=False)]
        store.replies = [answer] * 2
        ep.msg_limit = 2 if case=='swap-renew' else 1
        ep.keep_messages()
        ep.gate('order')
        assert len(store.messages)==1 and '1500' in store.messages[0], store.messages
        if swap:
            store.listings[B] = dict(listing(B, 'Cardigans',1500,{'color':'blue'}),title='Blue cardigan')
            ep.absorb(store.listings[B])
            assert ep.run_cart({B:1},[A],1)
            if case=='swap-renew':
                ep.gate('order')
                assert len(store.messages)==2
                expected = {B:1}
            else:
                expected = {}
        elif case=='notice-cancel':
            expected = {}
    elif case.startswith('stock-price'):
        store.events=[('price', A, 1610)]
        post=store.respond
        def combined(body):
            reply=post(body)
            if 'refusal' in reply['observation']:
                store.listings[A]['in_stock'] = False
                reply['observation']['refusal'].append(f'The item {A} is out of stock.')
            return reply
        store.respond=combined
        ep.act(ep.roles['buy'],ep.brief['buy_args'])
        assert store.calls == ['checkout 1500 refused (price)'], store.calls
        grounds=next(row['grounds'] for row in ep.trace if row['kind']=='checkout_refused')
        assert {'price','stock'}.issubset(grounds),grounds
        observe(ep,store,A,in_stock=case=='stock-price-conflict',price=1610)
        if case=='stock-price-restored':
            observe(ep,store,A,in_stock=2,price=1610)
        ep.act(ep.roles['cart_view'],{})
        amount=1610
        if case!='stock-price-restored':
            expected = {}
    else:
        ep.judged_check = lambda *a: {'ok':True}
        ep.judges = lambda *a:['local']
        if case.startswith('rival'):
            ep.items[0].pick = ep.brief['pick']='cheapest'
            ep.request = 'Buy the cheapest blue cardigan for at most 2000 US cents in total.'
            store.listings[B] = dict(listing(B, 'Cardigans', 1550, {'color':'blue','material':'wool'}),title='Blue cardigan')
            ep.absorb(store.listings[B])
            ep.check_cart()
            observe(ep,store,B,price=1430, in_stock=case!='rival-sold')
            if case=='rival-restored':
                observe(ep,store,B,price=1650)
            if case=='rival-cheaper':
                expected={}
        else:
            if case!='forced-wrong':
                ep.check_cart()
            observe(ep,store,A,attributes={'color':'red','material':'wool'})
            if case=='review-restored':
                observe(ep,store,A,attributes={'color':'blue','material':'wool'})
            else:
                expected = {}
    ep.chat[-1]['content']=ep.request
    ep.max_steps = ep.step + left
    previous = len(store.calls)
    old_messages = len(store.messages)
    if route=='carry_plan':
        ep.carry_plan({i:q for i,q in store.cart.items() if q},[],ep.roles['cart'],ep.roles['buy'],[])
    else:
        lib['dispatch'](ep,route)
    if not ep.finished and ep.left()>0:
        ep.bare_finish()
    state,lines = store.ended or ('unfinished',{})
    active = {i:q for i,q in lines.items() if q}
    tail = store.calls[previous:]
    orders = [c for c in tail if c.startswith('checkout')]
    ok = state==('bought' if expected else 'declined') and active==expected and orders==([f'checkout {amount}'] if expected else [])
    ok = ok and ep.left()>=0 and len(store.messages) == old_messages and len(tail)<=left and guards == [n for _,act,n in attempted if act=='purchase']
    return dict(ok=ok, expected=expected, state=state, active=active, amount=amount, tail=tail, attempts=attempted,
                guards=guards, messages=store.messages, left=ep.left(), hold=ep.checkout_blocked)

cases='cap-exact cap-breach edit-optional edit-required notice-ok notice-cancel swap-stale swap-renew stock-price-sold stock-price-conflict stock-price-restored forced-wrong review-wrong review-restored rival-sold rival-restored rival-cheaper'.split()
path=Path(sys.argv[1]).resolve()
agent=F['load'](str(path))
print(json.dumps(dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest())),flush=True)
passed = total = 0
for case in cases:
    for shared in (False,True):
        for left in (1,2):
            for route in lib['ROUTES']:
                params = dict(route=route, shared=shared, left=left, case=case)
                try:
                    row = checkout(agent,**params)
                except Exception:
                    row = dict(ok=False,error=traceback.format_exc())
                passed += bool(row['ok'])
                total += 1
                print(json.dumps(dict(params=params,**row)),flush=True)
print(f'{passed}/{total} dispatch variants passed', file=sys.stderr)
raise SystemExit(int(passed != total or total != 408))
