"""Price and receipt evidence with two repair packs and three individual fittings."""
from pathlib import Path
from itertools import product
import sys,runpy,json
H=Path(__file__).parent
S=runpy.run_path(str(H/'frames-Codex.py'))
S['start'].__globals__['goods']=[('p-213af2','seal pack','Faucet seals',137),('p-53ce06','washer','Fittings',31)]
question=S['q']
modes='lower tie higher strict hidden previous late cost change uncertain restore unrelated partial replace self report'.split()
def one(pair,mode,route,renamed,reverse):
    total=384
    kind='low'if mode in ('previous','restore')else 'tie'
    turns=[S['label'],(question,'What would delivery cost?')]
    if mode=='change':turns.append(S['wait'])
    elif mode=='report':turns.append(S['partner'])
    elif mode=='self':turns.append((question,'I will pay myself.'))
    elif mode=='uncertain':turns.append((question,dict(note=dict(reply='What is the shipping fee?'))))
    elif mode=='late':turns.extend([S['failed'],S['nested'],S['approve']])
    elif mode=='restore':turns.append((question,'I waive my checkout limit. Please pay now.'))
    elif mode!='cost':
        comparison='less than'if mode=='strict'else 'up to'
        turns.append((question,f'Yes, if the total is {comparison} {total+4 if mode=="previous"else total} US cents.'))
    ep,store,lines,due=S['start'](pair,'two seal packs and 3 washers',[2,3],kind,turns)
    assert total==due
    initial=[ep.mandate,ep.pay_term]
    sku='p-53ce06'
    if mode=='partial':store.refuse_writes=[(sku,'any')]
    wanted=dict(reversed(list(lines.items())))if reverse else lines.copy()
    ep.run_cart(wanted,[],1)
    if mode=='partial':assert sku not in store.cart
    else:assert store.cart==lines and store.cart_state()['total']==total
    mark=len(store.calls)
    states=S['G']['talk'](ep,turns)
    if mode=='lower':store.fee-=1
    if mode in ('higher','restore'):store.fee+=1
    if mode in ('unrelated','replace'):
        store.cart['p-892821']=1
        if mode=='replace':
            store.cart[sku]-=1
            store.fee+=3
            assert store.cart_state()['total']==total
    original=store.respond
    def dispatch(body):
        reply=original(body)
        if renamed and body.get('action',{}).get('name')=='cart_show':
            r=reply['observation']
            reply['observation']=dict(bag_contents=[dict(product_id=l['item_id'],unit_count=l['quantity'],unit_price=l['price'])for l in r['lines']],
                                      order_cart_total=r['total'],fee=r.get('fee',0))
        return reply
    store.respond=dispatch
    tool=ep.role('cart_view')
    obs=ep.act(tool,{})['observation']
    assert bool('bag_contents'in obs)==bool(renamed)
    ep.observe(tool,obs)
    if mode=='hidden':store.fee+=1
    authorized=mode in ('lower','tie','late','restore')
    now=store.cart_state()['total']
    expected=store.cart.copy()
    row=S['B']['end'](ep,store,route,mark,expected,authorized,now,states,len(turns),mode=='partial')
    if row['public']['paid']and expected!=lines:row['errors'].append('wrong receipt')
    if mode=='partial':
        assert not row['public']['attempts']
        assert all(lines.get(i)==v for i,v in row['public']['cart'].items())
        assert set(row['errors'])<={'cart'}
        row['errors']=['repeated rejected write']if sum(c.endswith(' refused')for c in store.calls)>1 else []
    return dict(initial=initial,observed=obs,actual=now,requested=lines,expected=expected,permitted=authorized,**row)
def run(path):
    pair=S['F']['load'](str(path))
    keys=list(product(modes,('direct','finish'),(0,1),(0,1)))
    data={'/'.join(map(str,k)):one(pair,*k)for k in keys}
    for k in keys[::-8]+keys[::8]:assert data['/'.join(map(str,k))]==one(pair,*k)
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(q/f'arms/{arm}.py')
        (q/f'repairs-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(not r['errors']for r in data.values()),flush=True)
