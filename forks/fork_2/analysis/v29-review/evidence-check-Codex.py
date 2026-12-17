"""Fresh comparison, detail and checkout fixtures for an equal-step read diagnostic."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import tempfile

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/'v21-instruments/fixture_store.py'))
C=runpy.run_path(str(HERE/'evidence-Codex.py'))
A,X,Y,Z,Q='p-c10001','p-h30009','p-h20002','p-h20003','p-h20004'
GAIN=['nested','quantity','sequential','layout','new-nouns','exact-total','ranked']
RISK=['corrected-detail','changed-price','wrong-choice','stock-change']
WIN=['complete-compare','regular','direct-fallback','first-choice','no-spare']
HOLD=['approval','shopper-choice','checkout-refresh','pending-edit','payment-hold','prior-edit-failed',
      'objective','unaffordable','zero-stock','unknown-stock','one-left','multiple-owners',
      'missing-attribute','row-veto','no-compare','not-enough-stock','quantity-unknown','partial',
      'single-user','linked','lower-ceiling','not-enough-room','all-unseen','broken-compare']
CASES=GAIN+RISK+WIN+HOLD


class Store(F['Store']):
    def respond(self,body):
        if body.get('actions'):
            obs=[self.respond({'action':a})['observation'] for a in body['actions']]
            return dict(observations=obs,finished=False,step=self.step)
        call=body.get('action') or {}
        args=call.get('args',{})
        name=call.get('name')
        if name=='compare_items':
            ids=args['items']
            self.step+=1
            self.calls.append('compare '+','.join(ids))
            rows=[self.compare[i] for i in ids]
            obs={'matches':rows}
            if self.variant not in ('regular','direct-fallback'):
                obs={'shelf':{'offer':obs}}
            if self.variant=='broken-compare':obs={'error':'cannot compare'}
            self.observed.append(obs)
            return dict(observation=obs,finished=False,step=self.step)
        result=super().respond(body)
        if name=='open_item':self.calls[-1]+=' '+args['item_id']
        return result


def episode(m,c,k):
    listing=F['LIB']['listing']
    item='sweater' if k=='new-nouns' else 'hoodie'
    shelf=item.title()+'s'
    quantity=2 if k in ('quantity','not-enough-stock','quantity-unknown') else 1
    items=[('cardigan','Cardigans',1,['color: blue']),(item,shelf,quantity,['color: black'])]
    if k=='multiple-owners':items.append(items[-1])
    if k=='single-user':items=items[1:]
    def row(ident,price,color):
        line=listing(ident,shelf,price,{'color':color,'material':'cotton'})
        line['in_stock']=3
        return line
    card=listing(A,'Cardigans',900,{'color':'blue','material':'cotton'})
    x,y,z=row(X,300,'red'),row(Y,420,'yellow'),row(Z,480,'black')
    if k=='complete-compare': y['attributes']['color']='black'
    if k in RISK or k in ('regular','direct-fallback','first-choice','no-spare'): x['attributes']['color']='black'
    if k in ('corrected-detail','changed-price','stock-change'):z['attributes']['color']='green'
    if k=='zero-stock':z['in_stock']=False
    if k=='unknown-stock':z.pop('in_stock')
    if k=='not-enough-stock':z['in_stock']=1
    if k=='quantity-unknown':z['in_stock']=True
    if k=='unaffordable':z['price']=1101
    rows=[card,x,y,z]
    if k=='layout':rows=[z,card,y,x]
    if k=='ranked':rows.append(row(Q,450,'brown'))
    if k=='no-spare':rows.remove(z)
    store=Store(rows)
    store.variant=k
    store.observed=[]
    store.compare={i:dict(v,attributes=v['attributes'].copy()) for i,v in store.listings.items()}
    if k in RISK:store.compare[X]['attributes']['color']='red'
    if k in ('direct-fallback','missing-attribute','all-unseen'):
        for i in (X,Y):
            if k=='missing-attribute':store.compare[i]['attributes'].pop('color')
            else:store.compare[i].pop('attributes')
    for i,line in store.listings.items():
        if i!=A:line.pop('attributes')
    cap=1380 if k=='exact-total' else 2000
    calls=[]
    cart=[] if k in ('partial','single-user') else [(A,1)]
    e=F['episode'](m,c,store,items,budget=cap,cart=cart,pick='cheapest' if k=='objective' else 'any',
                   model=lambda t:calls.append(1))
    # Search rows contain no product attributes. The store reveals them only on comparison or detail.
    store.listings={v['item_id']:v for v in rows}
    if k=='changed-price': store.listings[X]['price']=390
    if k=='stock-change': store.listings[Z]['in_stock']=False
    e.request='Buy '+('one blue cardigan and ' if k!='single-user' else '')+str(quantity)+' black '+item+('s' if quantity>1 else '')+' for at most '+str(cap)+' in total.'
    if k=='multiple-owners': e.request+=' Include another black '+item+'.'
    if k=='approval':e.request+=' Ask before checkout.'
    if k=='shopper-choice':e.request+=' Let me choose.'
    if k=='payment-hold':e.request+=' Do not check out.'
    if k=='objective':e.request+=' Choose the cheapest.'
    if k!='no-compare':
        e.roles['compare']='compare_items'
        e.schemas['compare_items']={'type':'object','properties':{'items':{'type':'array','items':{'type':'string'},'maxItems':2}},'required':['items']}
        e.facts_from['compare_items']=True
    e.roles['offer']=e.roles['open']
    e.env.groups=k!='sequential'
    n=1 if k=='single-user' else 2
    verdicts={X:(1,False),Y:(1,False),Z:(int(k=='ranked'),k=='row-veto'),Q:(0,False)}
    e.keep_verdicts([i for i in verdicts if i in e.rows],verdicts,e.row_needs(n),n)
    if k in ('approval','shopper-choice'):
        e.process=[{'when':'order' if k=='approval' else 'choose','step':'Ask me to approve','messages':1,'reply':True}]
        e.msg_limit=2
    if k=='payment-hold':e.mandate='hold'
    if k=='pending-edit':e.pending_write=True
    if k=='prior-edit-failed':e.failed_edits=1
    if k=='checkout-refresh':e.checkout_pending[X]={'price'}
    if k=='lower-ceiling':assert e.record_spending('My total budget is now 1000 US cents.', 'shopper reply')
    if k=='linked':e.bound=[(1,2)]
    keep=e.finish_keep()
    e.max_steps=e.step+keep+({'not-enough-room':0,'one-left':1}.get(k,3))
    before=dict(cart=dict(cart),qty=quantity,cap=cap,keep=keep,remaining=e.left(),contacts_left=e.msg_limit-e.msg_used,
                priority=e.rank_ids([n]),pick=e.pick_mode)
    prefix=json.dumps([e.request,e.rows,cart,e.row_verdicts,before],sort_keys=True)
    e.rank_unfit()
    reads=store.calls.copy()
    after=dict(remaining=e.left(),reserve=e.finish_keep(),ranked=[v['ids'] for v in e.trace if v['kind']=='rank_open'],
               requests=e.env.count-len(cart),groups=e.env.grouped)
    before['visible_sha256']=sha256((prefix+json.dumps(store.observed,sort_keys=True)).encode()).hexdigest()
    F['force_end'](e,m,e.request)
    state,bought=store.ended or ('unfinished',{})
    bought={i:q for i,q in bought.items() if q}
    total=sum(store.listings[i]['price']*q for i,q in bought.items())
    return dict(before=before,reads=reads,after=after,calls=store.calls,contacts=len(store.messages),models=len(calls),
                status=state,bought=bought,charge=total,remaining=e.left(),requests=e.env.count-len(cart))


def run():
    base=(HERE.parents[1]/'agent_v28.py').read_text()
    assert sha256(base.encode()).hexdigest()=='47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08'
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ('base','narrow','broad'):
            code=base if mode=='base' else C['change'](base,mode)
            file=Path(tmp)/(mode+'.py')
            file.write_text(code)
            m,c=F['load'](str(file))
            report[mode]=dict(sha256=sha256(code.encode()).hexdigest(),size=len(code.encode()),
                              episodes={k:episode(m,c,k) for k in CASES})
    for k in CASES:
        ref,narrow,broad=[report[mode]['episodes'][k] for mode in report]
        assert ref['before']==narrow['before']
        assert len(ref['reads'])==len(narrow['reads'])
        assert ref['after']==narrow['after']
        assert narrow['after']['remaining']>=narrow['after']['reserve']
        assert not narrow['contacts'] and not narrow['models'] and narrow['remaining']>=0
        assert narrow['status'] in ('bought','declined')
        if k in GAIN:
            assert ref['status']=='declined' and narrow['bought']=={A:1,Z:narrow['before']['qty']}
            assert narrow['charge']<=narrow['before']['cap'] and narrow['reads'][1]=='open_item '+Z
        if k in WIN+HOLD:
            assert ref==narrow and ref['status']==('bought' if k in WIN else 'declined')
        if k in RISK:
            assert ref['bought']=={A:1,X:1}
            if k=='wrong-choice':assert narrow['charge']==ref['charge']+180
            else:assert narrow['status']=='declined'
    assert len({report['base']['episodes'][k]['before']['visible_sha256'] for k in ['nested',*RISK]})==1
    assert report['broad']['episodes']['quantity-unknown']['status']=='bought'
    assert report['base']['episodes']['approval']['before']['keep']>report['base']['episodes']['nested']['before']['keep']
    assert 'p-h20003=1' in report['broad']['episodes']['payment-hold']['calls']
    return report


if __name__=='__main__':
    data=run()
    for k in CASES:
        b,n,u=[data[m]['episodes'][k] for m in data]
        print(k,b['status'],n['status'],b['charge'],n['charge'],n['reads']==b['reads'],n['models'],n['contacts'],b['reads']==u['reads'])
    (HERE/'evidence-check-Codex.json').write_text(json.dumps(data,indent=2)+'\n')
