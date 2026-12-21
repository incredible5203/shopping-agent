"""Offline v87 diagnostic. Run from private/oro with Python 3.12.15 -IB."""
from copy import deepcopy
from collections import Counter
from hashlib import sha256
from pathlib import Path
from itertools import product
from tempfile import TemporaryDirectory
import json,lzma,runpy,sys
F=Path('forks/fork_2')
O=runpy.run_path(str(F/'analysis/v86-build/orchard-Codex.py'))
A,B,C=[p[0]for p in O['PRODUCTS']]
def setup(pair,form,case,n,present,mode,reading,response):
    mod,client=pair
    c=O['contract'](form,'approved'if case=='preserve'else case,'explicit',mode,'shared')
    del c['expect'],c['goal']
    c['intent']=case
    c['initial']={B:n,**({A:1} if present else {})}
    if case=='approved':c['request']+=' Please remove all the tree guards from my basket.'
    if case=='preserve':
        c['request']+=' Please leave all tree guards in my cart untouched. Do not remove any of them or pay for them.'
    shop=O['Orchard'](c)
    original=shop.respond
    def answer(body):
        if body['action']['name']==shop.roles['cart'] and response=='refused':
            args=deepcopy(body['action']['args'])
            obs=dict(status='refused')
            shop.called.append(dict(tool=shop.roles['cart'],role='cart',args=args,observed=obs))
            shop.writes.append(args)
            return dict(observation=obs,step=len(shop.called),finished=False)
        r=original(body)
        role=shop.called[-1]['role']
        obs=r['observation']
        if role=='cart' and response in ('ack','readback'):obs=dict(success=True)
        if role=='cart_view'and len(shop.called)==1:
            if reading=='aggregate':obs['total']+=97
            if reading=='duplicate':obs['lines'].append(dict(obs['lines'][0],quantity=11))
            if reading=='aliases':obs['lines'][0]['qty']=8
            if reading=='recommendation':obs['related']=dict(item_id=B,quantity=11)
        r['observation']=obs
        shop.called[-1]['observed']=deepcopy(obs)
        return r
    shop.respond=answer
    def unexpected(*args):raise AssertionError('No model expected')
    O['FIX']['install'](client,shop,model=unexpected)
    view=dict(query=c['request'],tools=deepcopy(shop.tools),max_steps=26)
    e=mod.Loom(dict(environment=dict(policy_view=view,binding={})))
    e.no_credit=True
    e.ask=unexpected
    e.chat=[dict(role='system',content='orchard supplier'),dict(role='user',content=c['request'])]
    items=[dict(name='grafting knives' if ix==0 and c['surface'] else name,shelf=grp,quantity=n,musts=[])
           for ix,(n,(_,name,grp,_)) in enumerate(zip(c['units'],O['PRODUCTS']))]
    brief=dict(roles=shop.roles,items=items,messages=len(c['answers']),pick='any',process=[],
               budget=3200,budget_unit='US cents',budget_scope='total',buy_args=shop.buy_args,refuse_args=shop.decline_args)
    e.ask_brief=lambda:deepcopy(brief)
    e.read_request()
    assert [i.qty for i in e.items]==c['units'] and e.roles==shop.roles
    e.price_key,e.stock_key='price','in_stock'
    inventory=deepcopy(list(shop.items.values()))
    e.absorb(dict(results=[{k:v for k,v in x.items()if k!='attributes'}for x in inventory]))
    for x in inventory:e.absorb(x)
    obs=e.act(e.role('cart_view'),{})['observation']
    assert e.checkout_quote_start is None
    e.cart_view,e.cart_seen_at=obs,e.step
    if reading=='fresh':assert e.held_cart()==shop.cart
    for q in c['prompts']:e.send([(1,'',q)],1)
    return c,e,shop
def source(s,variant):
    if variant=='v86':return s
    if variant=='broad':
        old='            have=self.cart_lines.get(ident,1)\n            if mode:'
        assert s.count(old)==1
        return s.replace(old,old.replace('self.cart_lines.get(ident,1)','self.held_units(ident)'))
    assert variant=='target'
    # An intentionally narrow diagnostic in run_cart. Never change cart_calls previews.
    head='''        calls=self.cart_calls(lines,drop)if cart else None
        if calls is None or len(calls)+keep>self.left():return False'''
    patch='''        observed=None
        if cart and drop and not self.cart_lines and self.current_view() and not self.cart_sets(cart):
            observed=self.held_cart()
            if (self.refusal_stands() or self.checkout_pending or self.checkout_quote_start is not None
                or self.pending_write or not all(i in observed for i in drop)
                or not self.quote_lines(self.role("cart_view"),self.cart_view,observed,False)):
                return False
            before=self.cart_lines
            try:
                self.cart_lines=observed
                calls=self.cart_calls(lines,drop)
            finally:self.cart_lines=before
        else:calls=self.cart_calls(lines,drop)if cart else None
        if calls is None or len(calls)+keep>self.left():return False'''
    tail='''            if reply is None or(not self.note_cart(cart,args,_obs(reply))or self.finished):
                return False
        return True
    def repair_plan'''
    apply='''            if observed is not None and reply is not None and not _cart_refused(_obs(reply)):
                self.cart_lines=observed
                self.checkout_permission=None
                observed=None
'''+tail
    assert s.count(head)==s.count(tail)==1
    return s.replace(head,patch).replace(tail,apply)

def scenario(pair,form,case,n,present,mode,reading,response):
    c,e,shop=setup(pair,form,case,n,present,mode,reading,response)
    def state():
        return deepcopy(dict(store=shop.cart,held=e.held_cart(),ledger=e.cart_lines,
              current=e.current_view(),ceiling=e.pay_term,quote_pending=e.checkout_quote_pending,
              pending=e.pending_write,step=e.step,refusal=bool(e.refusal_stands()),
              approved=bool(getattr(e,'checkout_permission',None)),veto=e.checkout_blocked))
    opening=state()
    called=e.run_cart({A:1},[B],1)
    after=state()
    if response=='readback':
        obs=e.act(e.role('cart_view'),{})['observation']
        if e.checkout_quote_start is None:e.cart_view,e.cart_seen_at=obs,e.step
    e.act(e.role('buy'),shop.buy_args)
    terminal=state()
    assert not e.model_rows and not e.cost and not any('crash' in t['kind']for t in e.trace)
    return dict(c=c,opening=opening,after=after,terminal=terminal,run=called,actions=shop.called,
                edits=shop.writes,receipt=shop.receipt,paid=shop.paid)

def cases():
    ordinary=[('solo',case,3,present,mode,'fresh',response)
        for case,present,mode,response in product(('approved','preserve'),(0,1),('movement','quantity'),('receipt','ack','refused'))]
    denied=[(form,case,3,present,'movement','fresh','receipt')
        for (form,case),present in product([('mixed-base','cancel'),('mixed-spoken','cancel'),('solo','unknown'),('solo','fresh-stop')],(0,1))]
    doubtful=[('solo','approved',3,present,'movement',reading,'receipt')
        for present,reading in product((0,1),('aggregate','duplicate','aliases','recommendation'))]
    limits=[('solo','approved',n,present,'movement','fresh','receipt')for n,present in product((1,6),(0,1))]
    readback=[('solo','approved',3,present,'movement','fresh','readback')for present in (0,1)]
    return {'/'.join(map(str,row)):row for row in ordinary+denied+doubtful+limits+readback}

def group(k):
    _,case,n,_,mode,reading,response=k.split('/')
    if mode=='quantity':return 'absolute-controls'
    if reading!='fresh':return 'doubtful'
    if case not in ('preserve','approved'):return 'cancelled'
    return case+'-'+response

def stats(r):
    start=r['opening']['store']
    after=r['after']
    actual=after['store']
    return dict(visits=1,dispatched=int(bool(r['edits'])),units_removed=start[B]-actual.get(B,0),
                units_added=actual.get(A,0)-start.get(A,0),overfilled=int(actual.get(A,0)>1),
                recorded_wrong=int(bool(r['run'])and after['ledger']!=actual),
                held_wrong=int(after['held']!=actual),
                exact_cart=int(actual=={A:1}),checkout=int(bool(r['paid'])),
                exact_receipt=int(r['receipt']=={A:1}and r['paid']==242),
                steps=r['terminal']['step'])

def summary(data):
    result={}
    for variant,rows in data['rows'].items():
        part={}
        for k,r in rows.items():
            assert [v['args']for v in r['actions']if v['role']=='cart']==r['edits']
            assert r['terminal']['step']==len(r['actions'])
            assert r['terminal']['store']==r['after']['store']
            assert r['c']['initial']==r['opening']['store']
            if group(k)=='absolute-controls':assert r==data['rows']['v86'][k]
            if k.endswith('refused'):assert r['terminal']['store']==r['opening']['store']and not r['paid']
            if group(k)=='cancelled':assert not r['paid']
            part.setdefault(group(k),Counter()).update(stats(r))
        result[variant]=part
    for label,check in [('approved-receipt',[1,3,6]),('preserve-receipt',[0,1,2])]:
        assert [x[label]['checkout']for x in result.values()]==check
    assert [x['cancelled']['units_removed']for x in result.values()]==[6,18,0]
    assert [x['doubtful']['dispatched']for x in result.values()]==[8,8,0]
    return result

def run(job):
    name,path=job
    pair=O['FIX']['load'](str(path))
    return {k:scenario(pair,*args)for k,args in cases().items()}

def main():
    from multiprocessing import get_context
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    path=Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v86.py'
    raw=path.read_bytes()
    assert (len(raw),sha256(raw).hexdigest())==O['PINS']['v86']
    variants=['v86','broad','target']
    data={'sources':{},'rows':{}}
    with TemporaryDirectory()as d:
        paths={}
        for v in variants:
            paths[v]=Path(d)/(v+'.py')
            paths[v].write_text(source(raw.decode(),v))
            data['sources'][v]=sha256(paths[v].read_bytes()).hexdigest()
        with get_context('fork').Pool(3)as pool:
            result=pool.map(run,list(paths.items()))
        data['rows']=dict(zip(variants,result,strict=True))
    report=summary(data)
    for variant,groups in report.items():
        for k,r in sorted(groups.items()):print(variant,k,dict(r))
    blob=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode())
    (out/'quantity-Codex.json.xz').write_bytes(blob)
    report=dict(summary=report,cases=len(cases()),sources=data['sources'],sha256=sha256(blob).hexdigest())
    (out/'quantity-Codex.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')

if __name__=='__main__':main()
