"""Falsification at an uncertain cart read with isolated state branches and no external side effects."""
from copy import deepcopy,copy
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'quantity-Codex.py'))
T,D,pack,sha=[Q[k]for k in ('T','D','pack','sha')]
class Found(Exception):pass
class Dispatched(Exception):pass
def observe(pair,m,c):
    cls=pair[0].Loom
    old=cls.checkout_observed
    def intercept(ep,tool,seen):
        if ep.pending_write and tool==ep.role('cart_view'):
            raise Found(ep,tool,deepcopy(seen))
        return old(ep,tool,seen)
    cls.checkout_observed=intercept
    try:D['M']['visit'](m,pair,c)
    except Found as e:return e.args
    finally:cls.checkout_observed=old
    raise AssertionError('no pending read')
def examine(original,tool,body,kind,cart):
    ep=copy(original)
    for k in ('cart_lines','checkout_quote_start','checkout_pending','checkout_reads'):
        setattr(ep,k,deepcopy(getattr(original,k)))
    ep.trace=type(original.trace)(ep.clock)
    # Only this observation varies. No simulator state or model answer is changed.
    row=deepcopy(body)
    lines=row['lines']
    first=lines[0]
    if kind=='duplicate':lines[-1]=first.copy()
    if kind=='missing':lines.pop()
    if kind=='extra':lines.append(first.copy())
    if kind=='swapped':first['item_id']='different'
    if kind=='quantity':first['qty']+=1
    if kind=='bool':first['qty']=True
    if kind=='counts':first['units']=first['qty']+1
    if kind=='ids':first['sku']='different'
    if kind=='pending':row['pending']=True
    if kind=='rejected':row['success']=False
    if kind=='ambiguous':row['items']=deepcopy(lines)
    if kind=='no_units':first.pop('qty')
    if kind=='no_id':first.pop('item_id')
    if kind=='bad_line':first['partial']=True
    if kind=='older':ep.cart_at+=1
    if kind=='same_step':
        ep.cart_at=ep.step
        ep.checkout_quote_start=ep.cart_at,ep.checkout_quote_start[1]
    if kind=='valid':
        row.pop('shipping_fee',None)
        row['delivery_fee']=0
    if kind=='alias':
        for item in lines:item['quantity ordered']=item.pop('qty')
    old=ep.cart_lines.copy()
    expected=ep.checkout_quote_start[1].copy()
    assert old!=expected
    ep.checkout_observed(tool,row)
    state=dict(ledger=ep.cart_lines==expected,unchanged=ep.cart_lines==old,unconfirmed=ep.pending_write,
        money_pending=ep.checkout_quote_pending,receipt=bool(ep.payment_receipt),priced=bool(ep.checkout_quote_checked),
        current=ep.current_view(),lock=bool(getattr(ep,'count_lock',False)))
    # A proposed repeat must stop before dispatch. Suppress optional re-reads in this isolated test only.
    ep.refresh_checkout=lambda:None
    def stop(*args,**kw):raise Dispatched
    env=type(ep.env)
    oldcall=env.call
    env.call=stop
    def sent(name,args):
        try:type(ep).act(ep,ep.role(name),deepcopy(args))
        except Dispatched:return True
        return False
    try:
        state['write']=sent('cart',cart)
        state['pay']=sent('buy',ep.brief['buy_args'])
    finally:env.call=oldcall
    return state
def run(q):
    deck=Q['deck']()
    cases=[(n,k,m,c,b)for n,k,m,c,b in deck if c['shape']=='kit' and b['frames'][-1]['pending']]
    assert cases
    kinds='original alias valid duplicate missing extra swapped quantity bool counts ids pending rejected ambiguous no_units no_id bad_line older same_step'.split()
    data={}
    summaries={}
    stem='challenge-joint' if '--window' in sys.argv else 'challenge'
    for arm in (('base96','window') if '--window' in sys.argv else ('base96','unverified','ledger','clear','separate','guarded')):
        pair=Q['load'](str(q/f'arms/{arm}.py'))
        cases_out=data[arm]={}
        total=summaries[arm]=Counter()
        for n,k,m,c,b in cases:
            ep,tool,body=observe(pair,m,c)
            writes=b['result']['writes']
            outcomes={kind:examine(ep,tool,body,kind,writes[-1])for kind in kinds}
            cases_out[n+'/'+k]=outcomes
            for kind,r in outcomes.items():
                total['states']+=1
                if kind=='valid':
                    total['recoveries']+=int(r['ledger']and not r['unconfirmed']and r['receipt']and r['priced']and r['current']and not r['lock']and r['write'])
                else:
                    good=kind in ('original','alias')
                    total['tracked']+=int(good and r['ledger']and not r['unconfirmed'])
                    total['wrong_update']+=int(not good and (not r['unchanged']or not r['unconfirmed']))
                    total['edit_risk']+=int(r['write'])
                    total['charge_risk']+=int(r['pay']or r['receipt']or r['priced']or not r['money_pending']or r['current'])
        print(arm,total,flush=True)
    (q/(stem+'.json.xz')).write_bytes(lzma.compress(pack(data),preset=3))
    (q/(stem+'.json')).write_text(json.dumps(dict(histories=len(cases),kinds=kinds,stats=summaries,
      archive=sha((q/(stem+'.json.xz')).read_bytes())),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
