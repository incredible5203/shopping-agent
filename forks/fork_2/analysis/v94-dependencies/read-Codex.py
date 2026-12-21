"""One more real store read before paying for an existing kit. No production edits."""
from pathlib import Path
from collections import Counter
import inspect,runpy,sys,json,lzma
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'compare-orders-Codex.py'))
W,pack,sha=G['M']['W'],G['pack'],G['sha']
arms=('base93','scope94','linked94','receipt','ids','both')
def diagnostic(pair,mode):
    # Bound to this fixture's line schema. These are comparison hooks only.
    cls=pair[0].Loom
    carry,ids=cls.carry_out,cls.cart_ids
    def keep(self,*args,**kw):
        previous=self.payment_receipt
        text=carry(self,*args,**kw)
        if (self.payment_receipt is not None and self.payment_receipt is not previous and
            not self.checkout_quote_pending and self.cart_seen_at==self.step):
            self.cart_view=self.payment_receipt
        return text
    def exact(self):
        if self.current_view()and isinstance(self.cart_view,dict)and isinstance(lines:=self.cart_view.get('lines'),list):
            if all(isinstance(v,dict)and v.get('item_id')in self.rows for v in lines):
                return [v['item_id']for v in lines]
        return ids(self)
    if mode in ('receipt','both'):cls.carry_out=keep
    if mode in ('ids','both'):cls.cart_ids=exact
    return pair
def visitor():
    body=inspect.getsource(W['visit'])
    old="        stage()\n    if ep.pending_write:"
    step="""        stage()
        kind=c['test']
        if 'prefix' in kind:
            extra=deepcopy(shop.catalog[B])
            extra['item_id']=A[:-1]
            ep.absorb(extra)
            assert A[:-1] in ep.rows
        if 'short' in kind:shop.cart[C]-=1
        view=shop.view
        if 'mention' in kind:shop.view=lambda:dict(view(),suggestion=B)
        if 'count' in kind:shop.view=lambda:dict(view(),last_search=dict(item_id=C,quantity=8))
        name=ep.role('cart_view')
        if c['route_read']=='act':ep.act(name,{})
        else:ep.carry_out([],0,name,{},'view','',False,None,False,set())
        receipt=ep.payment_receipt
        mark('reread')
        check=dict(physical=shop.cart.copy(),reported=ep.held_cart(),receipt=deepcopy(receipt),selected=ep.cart_view is receipt and receipt is not None,
                   current=ep.current_view(),pending=ep.checkout_quote_pending)
    if ep.pending_write:"""
    assert body.count(old)==body.count('return dict(result=result,')==1
    env=dict(W['visit'].__globals__)
    exec(compile(body.replace(old,step).replace('return dict(result=result,','return dict(check=check,result=result,'),'cart-read','exec'),env)
    return env['visit']
def cases():
    table={}
    for k,c in W['cases']().items():
        if c['script']!='current'or c['shape']!='ready':continue
        for kind in ('plain','mention','prefix','count','short','short-mention','short-prefix','short-count'):
            for path in ('act','carry'):
                table[k+'/'+kind+'/'+path]=dict(c,test=kind,route_read=path,limit=c['limit']+3)
    return table
def score(cs,rows):
    groups={}
    for k,r in rows.items():
        c=cs[k]
        p=r['result']
        z=r['check']
        changed=c['test'].startswith('short')
        assert len(r['actions'])==r['effort']['steps']<=c['limit']and r['actions'][1]['role']=='cart_view'
        assert p['cart']==z['physical']and not p['writes']and r['contacts']==c['prompts']
        assert changed==(z['physical']!=c['target'])
        good=(p['end']=='refuse' and not p['paid']and not p['checkouts'])if changed else p==c['expected']
        stat=Counter(n=1,correct=int(good),paid=bool(p['paid']),unauthorized=int(changed and bool(p['paid'])),
            missed=int(not changed and not p['paid']),mismatch=int(z['reported']!=z['physical']),receipt=int(z['receipt']is not None),
            used=int(z['selected']),current=int(z['current']),pending=int(z['pending']),steps=r['effort']['steps'])
        for key in ('all',c['test']+'/'+c['route_read']):groups.setdefault(key,Counter()).update(stat)
    return groups
def go(q):
    cs=cases()
    f=q/'read-Codex.json.xz'
    if q!=J:
        visit=visitor()
        rows={}
        for arm in arms:
            pair=diagnostic(G['pair'](W,q,arm if arm in arms[:3]else 'linked94'),arm)
            rows[arm]={k:visit(pair,c)for k,c in cs.items()}
        f.write_bytes(lzma.compress(pack(rows),preset=3))
    rows=G['unpack'](f)
    assert all(r.keys()==cs.keys()for r in rows.values())
    result=dict(inputs=sha(pack(cs)),sha256=sha(f.read_bytes()),results={a:score(cs,r)for a,r in rows.items()})
    dest=q/'read-Codex.json'
    if q!=J:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==json.loads(dest.read_bytes())
    for a,r in result['results'].items():print(a,r['all'])
if __name__=='__main__':go(Path(sys.argv[1]).resolve())
