"""Run offline from any directory. Optional argument is a combined agent to compare."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'agent_v28.py'
C=runpy.run_path(str(HERE/'coverage-Codex.py'))
F=runpy.run_path(str(HERE.parent/'v21-instruments/fixture_store.py'))
SHA='47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08'
A,B,D,H='p-c10001','p-h30009','p-h20002','p-h40004'
GAIN=['qualified','three','first','amount-equal','explicit-two','six','new-nouns']
WIN=['complete','regular','existing-cheaper','held-multi','single','without-shadow']
NEG=['shared-stock','held-short','stock-short','bool-two','out-of-stock','no-stock','wrong-owner',
     'accessory','conflicting-shelf','unseen-title','wrong-color','missing-color','no-detail','second-option',
     'new-need','over-total','unknown-cap','each','lowered','permission','approval','choice','conditional','previous-refusal',
     'pending-stock','pending-write','failed-edit','only-one-step','no-held','short-three','objective','missing-held-proof',
     'prior-veto','two-owners','already-blocked','hold-add','excluded','conditional-words','conflict']
CASES=GAIN+WIN+NEG


def trial(module, case, inspect=False):
    m,c=module
    one='jacket' if case=='new-nouns' else 'cardigan'
    two='scarf' if case=='new-nouns' else 'hoodie'
    exact=two.title()+'s'
    aisle='Travel '+exact
    attrs={'color':'black','material':'cotton'}
    q=2 if case in ('explicit-two','stock-short','bool-two','held-multi') else 1
    h=2 if case=='held-short' else 1
    budget={'amount-equal':1740,'over-total':1739,'unknown-cap':None}.get(case,5000)
    shelf=exact if case=='conflicting-shelf' else 'Seasonal Clothing'
    items=[(one,one.title()+'s',h,['color: blue']),(two,shelf,q,['color: black'])]
    listing=F['LIB']['listing']
    rows=[listing(A,items[0][1],900,{'color':'blue','material':'cotton'}),
          listing(B,aisle,840,attrs),listing(D,exact,860,dict(attrs,color='green'))]
    rows[1]['title']=two.title()
    cart={A:1}
    expected={A:h,B:q}
    if case in ('regular','existing-cheaper','complete','held-multi'):
        rows[2]['attributes']['color']='black'
        rows[2]['price']=700 if case=='existing-cheaper' else 860
        if case in ('complete','held-multi'): cart[D]=q
        if q==2: rows[2]['in_stock']=2
        expected={A:1,D:q}
    if case in ('three','six','short-three'):
        for i,noun in enumerate(['helmet','wallet','bottle','pencil'][:4 if case=='six' else 1]):
            ident=f'p-e0000{i}'
            items.append((noun,noun.title()+'s',1,['color: red']))
            rows.append(listing(ident,items[-1][1],300,dict(attrs,color='red')))
            if case!='short-three': cart[ident]=1
            expected[ident]=1
    if case=='first': items.reverse()
    if case=='single': items=items[:1]; expected={A:1}
    if case=='without-shadow': rows.pop()
    if case=='shared-stock':
        items.append(items[1]); cart[B]=1; rows[1]['in_stock']=1
    if case=='two-owners': items.append(items[0]); cart[D]=1
    if case=='no-held': cart={}
    if case=='second-option': rows.append(dict(rows[1],item_id=H))
    if case=='wrong-owner': rows[1]['category']=items[0][1]
    if case=='accessory': rows[1]['title']='Hoodie case for travel'
    if case=='unseen-title': rows[1]['title']=''
    if case=='wrong-color': attrs['color']='green'
    if case=='missing-color': attrs.pop('color')
    if case=='conflict': attrs['Color']='green'
    if case=='missing-held-proof': rows[0]['attributes'].pop('color')
    if case=='explicit-two': rows[1]['in_stock']=2
    if case=='stock-short': rows[1]['in_stock']=1
    if case=='out-of-stock': rows[1]['in_stock']=False
    if case=='no-stock': rows[1].pop('in_stock')
    calls=[]
    store=F['Store'](rows)
    e=F['episode'](m,c,store,items,budget=budget,cart=list(cart.items()),scope='each' if case=='each' else 'total',
                   steps=2 if case=='only-one-step' else 28,pick='least' if case=='objective' else 'any',
                   model=lambda text:calls.append(1))
    goods=' and '.join(f"{n} {needs[0].split()[-1]} {name}{'s' if n>1 else ''}" for name,_,n,needs in items)
    request='Buy '+goods+(f' for at most {budget} '+('each' if case=='each' else 'in total') if budget else '')+'.'
    if case=='hold-add': request+=' Do not add anything to my cart.'
    if case=='conditional-words': request+=' Buy only if I confirm.'
    if case=='excluded': request+=' No travel hoodies.'
    e.request=request
    e.mandate=e.request_scope()
    if case=='no-detail': e.full.pop(B,None)
    if case=='new-need': e.items[1].told.append('material: silk')
    if case=='permission': e.mandate='hold'
    if case in ('approval','choice'):
        e.process=[{'when':'order' if case=='approval' else 'choose','step':'Ask me to approve','messages':1,'reply':True}]
    if case=='conditional': e.pay_term=(1500,False)
    if case=='previous-refusal': e.proven_refused.add(B)
    if case=='pending-stock': e.checkout_pending[B]={'stock'}
    if case=='pending-write': e.pending_write=True
    if case=='failed-edit': e.failed_edits=1
    if case=='lowered': e.stated_limit=1739
    if case=='prior-veto': e.refused_orders.add(tuple(sorted(expected.items())))
    if case=='already-blocked': e.checkout_blocked=m.CART_VETO
    target=next((k for k,i in e.numbered() if i.name==two),1)
    if inspect:
        return {'active':e.needs_now(),'owned':e.line_owners(list(cart)+[B]),'all':e.item_ids(target),'named':e.named_ids(target),
                'proven':e.proven_candidates(target),'review':e.review_listing(B,target,q),'plan':e.proven_basket()}
    F['force_end'](e,m,request)
    result=F['outcome'](e,store)
    result.update(cart=store.cart,steps=store.step-len(cart),models=len(calls),
                  blocks=[t.get('why') for t in e.trace if t['kind']=='checkout_blocked'])
    return dict(request=request,cart=cart,expected=expected,probe=trial(module,case,inspect=True),result=result)


def run(variants):
    with tempfile.TemporaryDirectory() as sandbox:
        modules={}
        for name,source in variants.items():
            path=Path(sandbox)/f'{name}.py'
            path.write_text(source)
            modules[name]=F['load'](str(path))
        entries={}
        for case in CASES:
            records={name:trial(module,case) for name,module in modules.items()}
            base=records['base']
            r=base['result']
            row={k:v for k,v in base.items() if k!='result'}
            row['results']={'base':r}
            row['plans']={}
            for name,other in records.items():
                o=other['result']
                if o!=r: row['results'][name]=o
                if other['probe']['plan']!=base['probe']['plan']: row['plans'][name]=other['probe']['plan']
                if name in ('base','broad','unscoped'): continue
                if case in GAIN:
                    assert r['outcome']=='declined' and o['bought']==base['expected'] and o['messages']==o['models']==0,(case,name,r,o)
                    assert all(o['bought'].get(i)==n for i,n in base['cart'].items())
                    assert o['steps']==2 and len(o['calls'])==2 and o['calls'][1].startswith('checkout ')
                else:
                    assert o==r and name not in row['plans'],(case,name,r,o)
                    if case in WIN: assert r['bought']==base['expected'],(case,r)
                    if case in NEG: assert r['calls']==['end_without_buying'] and r['cart']==base['cart'],(case,r)
            entries[case]=row
        return entries


def main():
    source=BASE.read_text()
    assert sha256(source.encode()).hexdigest()==SHA
    variants={'base':source,'narrow':C['change'](source),'broad':C['broad'](source)}
    before,remainder=variants['narrow'].split('                clauses = []\n                for n,owner in self.numbered():\n')
    variants['unscoped']=before+'                for i in self.item_ids(number):\n'+remainder.split('                for i in self.item_ids(number):\n',1)[1]
    if sys.argv[1:]: variants['combined']=Path(sys.argv[1]).read_text()
    rows=run(variants)
    for case in ('hold-add','excluded','conditional-words'):
        assert rows[case]['results']['unscoped']['outcome']=='bought'
    assert rows['accessory']['results']['broad']['outcome']=='bought'
    info={'variants':{k:[len(v.encode()),sha256(v.encode()).hexdigest()] for k,v in variants.items()},
          'groups':{'gain':GAIN,'protected':WIN,'adverse':NEG},
          'broad_deltas':[k for k,row in rows.items() if 'broad' in row['results']],
          'unscoped_deltas':[k for k,row in rows.items() if 'unscoped' in row['results']],
          'positions':{k:sum(len(rows[n]['expected']) for n in group) for k,group in [('gain',GAIN),('protected',WIN)]}}
    print(json.dumps(info,indent=2))
    if not sys.argv[1:]: (HERE/'coverage-Codex.json').write_text(json.dumps({'summary':info,'cases':rows},indent=2)+'\n')


if __name__=='__main__': main()
