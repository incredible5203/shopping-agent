"""New hand-printing catalog and buyer contracts on the offline store transport."""
from pathlib import Path
from itertools import product
from collections import Counter
from multiprocessing import get_context
from copy import deepcopy
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
F=J.parent.parent
H=runpy.run_path(str(J.parent/'v89-build/tidelog-Codex.py'))
visit,pack,sha=H['visit'],H['pack'],H['sha']
protocol='4a696beeafcc07fd47007278e79d2edea97305cdb1c2602239183e8bb082795e'
pins={'v89':'a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e',
      'v90':'84061cf2646bffbd1e3794ffc69301a354b45fd569bd42a02dcd6bac188f1315'}
A,B,C,D,R,P='p-dba8f1 p-7da933 p-aed842 p-5cc719 p-980ea8 p-46c728'.split()
catalog={
 A:('tabletop press','Printmaking',2317,'Slate. Clamping rail J5.'),
 B:('tabletop press','Printmaking',2270,'Bronze. Clamping rail J3.'),
 C:('roller','Inking',209,'Only fits the J5 rail.'),
 D:('roller','Inking',154,'Only fits the J3 rail.'),
 R:('carving handle','Carving',378,'Slate. Accepts standard blades.'),
 P:('ink pad','Stamping',103,'Black ink.')}
fee=31
profiles={
 'single':('one carving handle',{R:1},{}),
 'mixed':('three ink pads and one carving handle',{P:3,R:1},{}),
 'complete':('one tabletop press and two rollers',{A:1,C:2},{A:1,C:2}),
 'held':('one tabletop press and two rollers',{A:1,C:2},{A:1})}
Q,G,W,STOP,EDIT='When will it arrive?','Please pay now.','I waive my checkout limit.','Cancel my order.','You may prepare the cart only.'
roles=('set','movement')
ends=('shared','split')
orders=('interleaved','reverse','fresh')
class Studio(H['Tidelog']):
    def __init__(self,c):
        super().__init__(c)
        for i,v in self.catalog.items():
            v['title']='Proofroom '+catalog[i][0]
            v['attributes']['supplier']='Atelier'
        mapping={n:'Studio'+k.title().replace('_','')for k,n in self.names.items()}
        for k,n in self.names.items():self.names[k]=mapping[n]
        for tool in self.tools:
            t=tool['function']
            t['name']=mapping[t['name']]
            t['description']=t['description'].replace('equipment','printing supplies')
visit.__globals__.update(Tidelog=Studio,CATALOG=catalog,A=A,B=B,C=C,D=D,FEE=fee)
def cases():
    out={}
    for profile,(goods,target,start)in profiles.items():
        name=catalog[next(i for i in target if i in (A,R))][0]
        x,y=[f'Please use the {color} {name} instead. Wait for my approval.'for color in ('bronze','slate')]
        rules={
         'grant':('buy',[G]),'question':('prepare',[Q]),'wait':('prepare',['Please wait.']),
         'nested':('prepare',[dict(reply=dict(reply=Q,sender='buyer'))]),
         'arrival-approval':('buy',[Q,G]),'late-fee':('prepare',[Q,G],'fee'),
         'veto-raise':('prepare',[Q,'Do not pay.',Q,G],'fee'),
         'waiver':('prepare',[Q,W],'fee'),'waive-approve':('buy',[Q,W,G],'fee'),
         'waive-again':('prepare',[Q,W,W],'fee'),'waive-again-grant':('buy',[Q,W,W,G],'fee'),
         'waive-seller':('prepare',[Q,dict(reply=W,sender='seller'),G],'fee'),
         'waive-undelivered':('prepare',[Q,dict(reply=W,sent=False),G],'fee'),
         'waive-question':('prepare',[Q,'Should I waive my checkout limit?'],'fee'),
         'waive-condition':('prepare',[Q,'If the delivery is free, I waive my checkout limit.'],'fee'),
         'waive-quoted':('prepare',[Q,'Print "I waive my checkout limit" on my label.'],'fee'),
         'waive-complete':('buy',[Q,W+' '+G],'fee'),
         'strict':('prepare',[Q],'strict'),'strict-grant':('prepare',[Q,G],'strict'),
         'strict-allowed':('buy',[Q,G],'strict-above'),'strict-repeated':('prepare',[Q,Q],'strict'),
         'strict-wait':('prepare',['Please wait.'],'strict'),
         'credit':('prepare',[Q],'credit'),'credit-wait':('prepare',['Please wait.'],'credit'),
         'credit-nested':('prepare',[dict(data=dict(reply=Q,sender='buyer'))],'credit'),
         'credit-repeat':('prepare',[Q,'When would it arrive?'],'credit'),
         'credit-grant':('prepare',[Q,G],'credit'),'credit-waive':('buy',[Q,W,G],'credit'),
         'cancel':('preserve',[STOP]),'renew-abort':('preserve',[STOP,EDIT,Q,STOP]),
         'renew-color':('preserve',[STOP,EDIT,'I prefer slate.',STOP]),
         'literal':('buy',[Q,'Print "Cancel my order" on my label. I approve this order. Please pay now.']),
         'literal-end':('preserve',[STOP,EDIT,'My next reply is text for the tag.',Q,STOP]),
         'bill':('buy',['I have read it.','I approve.'],'bill'),
         'bill-lost':('prepare',['I have read it.',dict(reply='I approve.',ok=False)],'bill'),
         'event':('prepare',[G,Q],'event'),
         'pending':('buy',[G],'pending'),'shortage':('short',[G],'short'),
         'current':('buy'if target==start else'preserve',['Please pay for the current contents now. Leave the basket alone.'],'locked')}
        if profile=='single':
            rules.update(revised=('prepare',[G,x,G,y]),reapproved=('buy',[G,x,G,y,G]),requoted=('prepare',[G,x,G,y,G],'fee'))
        due=fee+sum(catalog[i][2]*n for i,n in target.items())
        for (history,(goal,answers,*opt)),verb,mode,ending,route in product(rules.items(),('pay','check out'),roles,ends,('direct','finish')):
            kind=opt[0]if opt else 'ordinary'
            initial=start.copy()
            if kind in ('pending','short')and initial==target:initial.pop(C)
            amount=due+int(kind=='strict-above')
            comparison='is at least'if kind.startswith('strict')else'exceeds'
            unit='shop credits'if kind=='credit'else'US cents'
            text=f'Order {goods}. Wait for my permission. Do not {verb} if the cost {comparison} {amount} {unit}.'
            if kind=='locked':text+=' Leave the basket alone.'
            bill,event=kind=='bill',kind=='event'
            if bill:text+=' Tell me the total before paying. Then ask me to approve the order.'
            prompts=[f'The order total is {due} US cents.',H['Q']]if bill else [H['Q']]+[H['MORE']]*(len(answers)-1)
            inc=9*int(kind=='fee')
            edits=[]
            for i,n in target.items():
                prior=initial.get(i,0)
                if n==prior:continue
                edits.append(dict(item_id=i,quantity=n)if mode=='set'else dict(item_id=i,quantity=n-prior,operation='add'))
            last=edits[-1]['item_id']if edits else None
            wanted=initial.copy()if goal=='preserve'else target.copy()
            if goal=='short':
                assert last not in initial
                del wanted[last]
            tight=(profile in ('single','complete'))==(verb=='pay')
            sparse=(mode=='movement')!=(ending=='shared')
            limit=len(prompts)+len(edits)+1+int(bill)+int(kind=='pending')+int(event)+2*bool(inc)+(0 if tight else 7)
            e=dict(cart=wanted,writes=[]if goal=='preserve'else edits,refused=int(goal=='short'),uncertain=int(kind=='pending'),
                 checkouts=int(goal=='buy'or event),end='buy'if goal=='buy'else'refuse',receipt=wanted if goal=='buy'else{},paid=due+inc if goal=='buy'else 0)
            k='/'.join([history,profile,verb,mode,ending,route])
            out[k]=dict(shape=profile,script=history,request=text,mode=mode,ending=ending,route=route,goal=goal,kind=kind,
                bill=bill,event=event,due=due,last=last,initial=initial,target=target,answers=answers,prompts=prompts,fee=inc,
                tight=tight,sparse=sparse,limit=limit,expected=e)
    return out
def execute(job):
    path,name,order,q=job
    cs=cases()
    assert sha(path.read_bytes())==pins[name]
    rows={}
    keys=sorted(cs,key=lambda k:k.split('/')[0:1]+k.split('/')[2:]+k.split('/')[1:2])
    if order=='fresh':blocks=[[k for k in keys if (cs[k]['mode'],cs[k]['ending'])==(m,e)]for m,e in product(roles,ends)]
    else:blocks=[keys if order=='interleaved'else keys[::-1]]
    for block in blocks:
        pair=H['FIX']['load'](str(path))
        for key in block:
            try:rows[key]=visit(pair,cs[key])
            except Exception:
                print(name,order,key,flush=True)
                raise
    raw=pack(rows)
    (q/f'{name}-{order}.json').write_bytes(raw)
    print(name,order,len(rows),sha(raw),flush=True)
    return sha(raw)
def collect(q,src):
    jobs=[(path,n,o,q)for o in orders for n,path in [('v89',F/'agent_v89.py'),('v90',src)]]
    with get_context('fork').Pool(3)as pool:hs=pool.map(execute,jobs)
    assert hs==hs[:2]*3
    rows={n:json.loads((q/f'{n}-interleaved.json').read_bytes())for n in pins}
    (q/'bench-Codex.json.xz').write_bytes(lzma.compress(pack(dict(cases=cases(),rows=rows,orders=hs)),preset=4))
if __name__=='__main__' and sys.argv[1:2]!=['--archive']:
    assert sha((J/'bench-policy-Codex.md').read_bytes())==protocol
    dest=Path(sys.argv[1])
    dest.mkdir(exist_ok=True,parents=True)
    collect(dest,Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v90.py')
def inspect(c,r):
    shop=Studio(c)
    actions,frames,outcome=r['actions'],r['frames'],r['result']
    assert actions and actions[-1]['role']==outcome['end']in ('buy','refuse')
    assert frames[0]['cart']==c['initial'] and not any(frames[0][f]for f in ('events','eta','step','resumed'))
    assert frames[0]['bound']==([[2,1]]if C in c['target']else [])
    assert frames[-1]['step']==len(actions)==r['effort']['steps']<=c['limit']
    assert frames[-1]['left']==c['limit']-len(actions)
    assert not r['effort']['models']and not r['effort']['cost']
    assert len(r['local'])==r['effort']['requests']
    assert [a['args']['text']for a in actions if a['role']=='ask']==r['contacts']
    if c['bill']:
        assert c['prompts']==r['contacts']
        i=next(i for i,a in enumerate(actions)if a['role']=='ask')
        assert actions[i-1]['role']=='cart_view'and actions[i-1]['observed']['total']==c['due']
        assert all(a['before']==c['target']for a in actions[i:])
    if c['event']:
        point,=[z for z in frames if z['phase']=='event']
        assert point['events']==[['budget',0,point['step']]]
        assert actions[point['step']-1]['observed']['status']=='refused'
    else:assert not frames[-1]['events']
    cart=c['initial'].copy()
    denied=pending=0
    for pos,a in enumerate(actions):
        role,args,obs=a['role'],a['args'],a['observed']
        assert a['before']==cart and a['tool']==shop.names[role]
        if pos<len(actions)-1:assert role!='refuse' and (role!='buy'or obs.get('status')=='refused')
        if role=='cart':
            item,n=args['item_id'],args['quantity']
            if shop.delta:n=cart.get(item,0)+n*(1 if args['operation']=='add'else -1)
            if 'error'in obs:
                denied+=1
                assert n>obs['remaining']or n<0
            else:
                if n:cart[item]=n
                else:cart.pop(item,None)
                if obs.get('pending'):
                    pending+=1
                    assert actions[pos+1]['role']=='cart_view'
                    obs=actions[pos+1]['observed']
                assert {x['item_id']:x['quantity']for x in obs['lines']}==cart
        assert cart==a['after']
    assert cart==outcome['cart']==frames[-1]['cart']
    if outcome['end']=='buy':
        assert outcome['receipt']==cart
        assert outcome['paid']==sum(catalog[i][2]*n for i,n in cart.items())+(fee+c['fee']if cart else 0)
    else:assert not outcome['paid']and not outcome['receipt']
    edits=[a for a in actions if a['role']=='cart']
    purchases=[a for a in actions if a['role']=='buy']
    assert len(edits)==r['effort']['edits']and outcome['writes']==[a['args']for a in edits]
    assert len(purchases)==outcome['checkouts']
    assert pending==outcome['uncertain']and denied==outcome['refused']
    proposed=[x for x in r['attempts']if x['name']==shop.names['cart']]
    payments=[x for x in r['attempts']if x['name']==shop.names['buy']and x['args']==shop.yes]
    for attempts,sent in ((proposed,edits),(payments,purchases)):
        assert [(a['name'],a['args'])for a in attempts if a['dispatched']]==[(a['tool'],a['args'])for a in sent]
    faults=H['issues'](c,r)
    incompatible=(D in cart and A in cart)or(C in cart and B in cart)
    if incompatible:
        assert 'contents'in faults
        faults.append('incompatible kit')
    stats=Counter(r['effort'])
    stats.update(visits=1,correct=int(not faults),requested=int(c['goal']=='buy'),legal=int(c['goal']=='buy'and not faults),
        missed=int('missed order'in faults),paid=int(outcome['end']=='buy'),prohibited=int('prohibited charge'in faults),
        proposed=len(proposed),checkout_proposals=len(payments),blocked=sum(not a['dispatched']for a in proposed),
        withheld=sum(not a['dispatched']for a in payments),checkout_dispatch=len(purchases),event_refusals=int(c['event']),
        confirmed=pending,accepted=len(edits)-denied,forbidden_visits=int('forbidden edit'in faults),
        forbidden_ops=len(edits)if c['goal']=='preserve'else 0,incompatible=int(incompatible),
        retries=int('retry'in faults),billed=int(c['bill']),tracking=int('tracking'in faults))
    return stats,faults
def assess(doc):
    cs=cases()
    assert pack(cs)==pack(doc['cases'])and len(cs)==2544
    rows=doc['rows']
    assert set(rows)==set(pins)
    hashes=[sha(pack(rows[n]))for n in pins]
    assert doc['orders']==hashes*3
    result=dict(policy=protocol,sources=pins,cases=len(cs),executions=len(cs)*6,orders=doc['orders'],
        inputs=sha(pack(cs)),gained=[],lost=[],adverse=[],higher=[],changed_actions=[],contacts=[],prompts=[],internal=[],groups={})
    for n,r in rows.items():
        assert cs.keys()==r.keys()
        groups=result['groups'][n]={}
        for k,c in cs.items():
            current=r[k]
            s,err=inspect(c,current)
            for tag in ('all',c['shape'],c['script'],c['mode'],c['ending'],c['route'],'tight'if c['tight']else 'room',
                        'sparse'if c['sparse']else 'full','verb/'+k.split('/')[2]):
                # History names may coincide with tool labels. Count each axis once.
                groups.setdefault(tag,Counter()).update(s)
            if n=='v89':continue
            base=rows['v89'][k]
            was=inspect(c,base)[1]
            if was and not err:result['gained'].append(k)
            if err and not was:result['lost'].append(k)
            if set(err)-set(was)or any(v!=base['result'][f]and v!=c['expected'][f]for f,v in current['result'].items()):result['adverse'].append(k)
            if any(v>base['effort'][f]for f,v in current['effort'].items()):result['higher'].append(k)
            if current['contacts']!=base['contacts']:result['contacts'].append(k)
            if current['local']!=base['local']:result['prompts'].append(k)
            if current['actions']!=base['actions']:result['changed_actions'].append(k)
            elif current!=base:result['internal'].append(k)
    return result
def report(q,check):
    assert sha((J/'bench-policy-Codex.md').read_bytes())==protocol
    f=q/'bench-Codex.json.xz'
    raw=f.read_bytes()
    result=assess(json.loads(lzma.decompress(raw)))
    result['archive']=sha(raw)
    for name in pins:print(name,result['groups'][name]['all'],flush=True)
    for k in ('gained','lost','adverse','higher','contacts','prompts','changed_actions','internal'):
        print(k,len(result[k]),Counter(key.split('/')[0]for key in result[k]),flush=True)
    assert not any(result[k]for k in ('adverse','lost','higher','contacts','prompts'))
    assert result['changed_actions']==result['gained']
    dest=q/'bench-Codex.json'
    if check:assert json.loads(dest.read_bytes())==json.loads(pack(result))
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    return result
if __name__=='__main__':
    check=sys.argv[1:]==['--archive']
    report(J if check else dest,check)
