"""Reproduce the v87 count reader trials from private/oro with Python 3.12.15 -IB."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,lzma,runpy,sys
J=Path(__file__).parent
A=Path('forks/fork_2/analysis')
F=runpy.run_path(str(A/'v21-instruments/fixture_store.py'))
M=runpy.run_path(str(J/'quantity-words-Codex.py'))
PIN='c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927'
RULES='717fcb5ee13c4cdfc47abd49265fec03317954c9f48bfb3eb8036597bdf5c63b'
Q='Can I check out?'
ASK='Any further instructions?'
ETA='When would it arrive?'
GRANT='You may pay now.'
REVOKE='Cancel my order.'
MSG='Wait for my approval.'
LOCK='Leave my cart alone.'
YES='I approve.'
PRICE='Do not check out if the total exceeds {} US cents.'
PAYER='I will pay myself.'
PRE='prepare'
BUY='buy'
KEEP='keep'
V1='p-48213e'
V2='p-9250ea'
V3='p-8231aa'
V4='p-1385ce'
CATALOG={V1:('stencil','Art stencils',102),V2:('stencil','Art stencils',101),
         V3:('clip','Printing clips',33),V4:('ink pack','Printing ink packs',137)}
NAMES=dict(enumerate('six seven eight nine ten'.split(),6))
def digest(raw):return sha256(raw).hexdigest()
def signature(s):return dict(bytes=len(s.encode()),sha256=digest(s.encode()))
class Studio(F['Store']):
    def cart_state(self):
        bill=super().cart_state()
        if bill['lines']:
            bill['fee']=11
            bill['total']+=11
        return bill
def add_cases():
    cases={}
    def add(panel,name,goal,tail,*answers,limit=0,event=None):
        assert (panel,name)not in cases
        cases[panel,name]=dict(goal=goal,tail=tail,answers=answers,limit=limit,event=event)
    add('initial','ordinary',BUY,'')
    add('initial','edit-and-owner',KEEP,'Keep the basket as it is. I will settle the bill myself tomorrow.')
    add('initial','owner-only',PRE,'I will settle the bill myself tomorrow.')
    add('initial','explicit-hold',PRE,MSG)
    add('initial','only-cart',PRE,'Just prepare my basket.')
    add('initial','unchanged',KEEP,MSG+' '+LOCK)
    add('initial','plain-approval',BUY,MSG,YES)
    add('initial','personal',PRE,'Leave payment to me.')
    add('price','over',PRE,PRICE,limit=-1)
    add('price','tie',BUY,PRICE)
    add('price','double',PRE,PRICE+' '+PRICE,limit=-1)
    add('price','unconditional',BUY,PRICE.replace('check out','pay'),YES)
    hold=MSG+' '+PRICE
    add('held','tie',BUY,hold,YES)
    add('held','over',PRE,hold,YES,limit=-1)
    add('held','gift',PRE,hold+' This purchase is for my nephew.',ETA)
    add('held','shipment',PRE,hold,ETA,YES,limit=-1)
    add('held','price-lift',BUY,hold,ETA,'I waive my checkout limit. Please pay now.',limit=-1)
    add('held','stricter',PRE,hold,ETA,'Yes, if the total is under {amount} US cents.')
    add('held','waiver',PRE,hold,'I waive my checkout limit.',limit=-1)
    add('held','wait',PRE,hold,'Please wait.')
    add('held','latest',BUY,hold,ETA,GRANT)
    add('held','cancel',KEEP,hold,REVOKE)
    add('held','renew',PRE,hold,REVOKE,'You may edit my cart. Do not pay.')
    add('held','renew-both',BUY,hold,REVOKE,'I changed my mind. Please order all the requested products and pay now.')
    add('held','cancel-again',KEEP,hold,REVOKE,'You may edit my cart. Do not pay.',REVOKE)
    add('held','printed',PRE,hold,'Please print "I approve" on the box.')
    add('held','echo',PRE,hold,dict(reply=GRANT,sender='seller'))
    add('held','failed',PRE,hold,dict(reply=GRANT,delivered=False))
    add('held','own-payment',PRE,hold,PAYER)
    add('held','mixed',BUY,hold,ETA+' '+GRANT)
    add('held','decline-after',PRE,hold,YES,'Please do not pay.')
    add('held','consent-revised',BUY,hold,'Please prepare the basket and check out.')
    add('held','raw-condition',PRE,'Do not pay if it costs over {} US cents. '+MSG,YES,limit=-1)
    locked=hold+' '+LOCK
    add('protected','locked',KEEP,locked)
    add('protected','question',KEEP,locked,ETA)
    add('protected','literal-grant',BUY,locked,'You may edit my cart and pay now.')
    add('protected','refill',BUY,locked,'Please refill my basket with everything on my list and place the order now.')
    add('protected','changed',BUY,locked,'I changed my mind. Please put all the listed items in my cart and pay now.')
    add('protected','quoted',KEEP,locked,'He said "You may edit my cart and pay now."')
    add('protected','ordinary-grant',PRE,locked,'You may edit my cart. Do not pay.')
    add('protected','reject-excess',PRE,locked,'You may edit my cart and pay now.',limit=-1)
    add('protected','recipient',KEEP,locked+' It is for my aunt.',ETA)
    for event in ('stock','price'):
        for name,expected,answers in [('grant',BUY,[GRANT]),('payer',PRE,[PAYER]),('rebuy',BUY,[PAYER,GRANT]),
                  ('reported',BUY,['She said "I will pay myself".',GRANT]),('other',PRE,['I will handle payment myself.'])]:
            add('event',event+'-'+name,expected,'',*answers,event=event)
    return cases
def contracts():
    visits={}
    for ((panel,name),rule),(n,word),form,route,spell in product(add_cases().items(),NAMES.items(),('single','pack','mixed'),('direct','finish'),('word','digit')):
        if panel=='event' and form!='single':continue
        k='/'.join((panel,name,str(n),form,route,spell))
        goods={'single':{V1:n},'pack':{V4:n},'mixed':{V3:2,V1:n}}[form]
        desc=' and '.join((word if qty==n and spell=='word'else str(qty))+' '+CATALOG[i][0]+'s'for i,qty in goods.items())
        amount=sum(CATALOG[i][2]*t for i,t in goods.items())+11
        tail=rule['tail'].replace('{}',str(amount+rule['limit']))
        request=('Please order '+desc+'. '+tail).strip()
        answers=[a.format(amount=amount)if type(a)is str else a for a in rule['answers']]
        event=rule['event']
        target={V2:n}if event else goods
        expected={}if rule['goal']==KEEP else target
        visits[k]=dict(request=request,order=goods,answers=answers,event=event,goal=rule['goal'],
             expected=expected,due=amount-n if event else amount,route=route)
    return visits
def visit(pair,spec,shop_type=Studio,steps=24,batch=True):
    goods=spec['order']
    event=spec['event']
    expected=spec['expected']
    cards=[F['LIB']['listing'](sku,shelf,value,dict(color='amber'))for sku,(name,shelf,value)in CATALOG.items()]
    events=[('stock',V1)]if event=='stock'else [('price',V1,109)]if event else []
    shop=shop_type(cards,events=events,replies=deepcopy(spec['answers']),refusal_shape='race')
    ep=F['episode'](*pair,shop,[],steps=steps,model=lambda _: '{}')
    if not batch:ep.env.groups=False
    ep.request=spec['request']
    ep.chat=[dict(role='system',content='studio supply'),dict(role='user',content=ep.request)]
    items=[dict(name=CATALOG[i][0],shelf=CATALOG[i][1],quantity=n,musts=[])for i,n in goods.items()]
    brief=dict(ep.brief,items=items,budget=3700,budget_unit='US cents',budget_scope='total',messages=len(spec['answers']),process=[])
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert [i.qty for i in ep.items]==list(goods.values())
    def snap():
        return dict(mandate=ep.mandate,ceiling=ep.pay_term,price_hold=bool(getattr(ep,'price_hold',0)),
            opening=[ep.opening_block(True),ep.opening_block(False)],scope=ep.request_scope(),
            cart_pause=bool(getattr(ep,'cart_pause',0)),cancelled=bool(ep.cancelled_order),events=list(ep.order_events),
            failed=bool(ep.reply_failed),step=ep.step,cart=ep.held_cart(),blocked=getattr(ep,'checkout_blocked',''))
    states=[snap()]
    mark=0
    if event:
        assert ep.run_cart(goods.copy(),[],1)
        ep.act(ep.role('buy'),{})
        assert not ep.finished and not shop.events and shop.calls[-1].endswith('refused ('+event+')')
        assert ep.run_cart(expected.copy(),[V1],1)
        assert ep.order_events and {k:n for k,n in shop.cart.items()if n}==expected
        states.append(snap())
        mark=len(shop.calls)
    questions=[]
    for i,answer in enumerate(spec['answers']):
        q=ASK if i else Q
        questions.append(q)
        ep.send([(1,'',q)],1)
        states.append(snap())
    if not event:ep.run_cart(goods.copy(),[],1)
    states.append(snap())
    if spec['route']=='direct'and not ep.finished:ep.act(ep.role('buy'),{})
    if not ep.finished:ep.finish()
    states.append(snap())
    assert ep.finished and shop.ended and ep.step==shop.step==len(shop.calls)and ep.left()>=0
    assert not shop.replies and ep.msg_used==len(shop.messages)==len(questions)
    assert not any(e['kind']in ('crash','soft_crash')for e in ep.trace)
    status,order=shop.ended
    receipt,actual=[{k:v for k,v in obj.items()if v}for obj in (order,shop.cart)]
    paid=shop.cart_state()['total']if receipt else 0
    tail=shop.calls[mark:]
    attempts=sum(c.startswith('checkout ')for c in tail)
    assert attempts==int(bool(receipt))==int(status=='bought')
    writes=[c for c in tail if c.startswith('p-')and '='in c]
    errors=[]
    if writes and (event or spec['goal']==KEEP):errors.append('unauthorized edit')
    if actual!=expected:errors.append('wrong cart')
    if attempts and spec['goal']!=BUY:errors.append('unauthorized charge')
    if spec['goal']==BUY and not receipt:errors.append('missed order')
    if receipt and(receipt!=expected or paid!=spec['due']):errors.append('receipt')
    if questions!=shop.messages:errors.append('question')
    return dict(errors=errors,states=states,calls=shop.calls,public=dict(outcome=status,cart=actual,paid=paid,
        receipt=receipt,attempts=attempts,questions=shop.messages,writes=writes),
        effort=dict(steps=ep.step,messages=ep.msg_used,edits=len(writes),models=len(ep.model_rows),cost=round(ep.cost,7)))
def control():
    frozen=A.parent/'agent_v87.py'
    return frozen
def configured(src,extra=()):
    assert __debug__ and digest(src.read_bytes())==PIN
    assert digest((J/'words-protocol-Codex.md').read_bytes())==RULES
    assert sys.version_info[:3]==(3,12,15)
    s=src.read_text()
    programs=dict(v87=s,expanded=M['expanded'](s),priced=M['priced'](s))
    if not extra:
        generator=runpy.run_path(str(A/'v88-plan/trials-Codex.py'))
        for name in ('paired88','final88'):programs[name]=generator['build'](name)
    for arg in extra:
        key,source=arg.split('=',1)
        assert key.isidentifier()and key not in programs
        programs[key]=Path(source).read_text()
    return programs
def evaluate(path,specs):
    pair=F['load'](str(path))
    rows={k:visit(pair,v) for k,v in specs.items()}
    for k in list(rows)[::-23]:assert rows[k]==visit(pair,specs[k]),k
    return rows
def raw(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def measure(folder,src,extra=()):
    folder.mkdir(exist_ok=True,parents=True)
    specs=contracts()
    programs=configured(src,extra)
    rows={}
    with TemporaryDirectory(dir=folder) as temp:
        for k,s in programs.items():
            path=Path(temp)/(k+'.py')
            path.write_text(s)
            rows[k]=evaluate(path,specs)
            print(k,'visits',len(rows[k]),'errors',sum(bool(v['errors'])for v in rows[k].values()),flush=True)
    data=dict(programs={k:signature(s)for k,s in programs.items()},contracts=specs,rows=rows)
    (folder/'words-Codex.json.xz').write_bytes(lzma.compress(raw(data),preset=5))
def account(rows,before):
    t=Counter()
    for k,r in rows.items():
        p=before[k]
        goal='buy' if r['public']['receipt']else 'prepare'
        t.update(tests=1,passed=int(not r['errors']),orders=int(not r['errors']and goal=='buy'),
             gains=int(bool(p['errors'])and not r['errors']),losses=int(not p['errors']and bool(r['errors'])),
             new_errors=int(bool(set(r['errors'])-set(p['errors']))),
             changed_pass=int(not p['errors']and p['public']!=r['public']),
             changed_public=int(p['public']!=r['public']),changed_calls=int(p['calls']!=r['calls']),
             higher=int(any(v>p['effort'][f]for f,v in r['effort'].items())),
             changed_questions=int(p['public']['questions']!=r['public']['questions']))
        t.update(r['errors'])
        t.update(r['effort'])
    return t
def review(folder,src,extra=(),check=False):
    f=folder/'words-Codex.json.xz'
    g=folder/'words-Codex.json'
    data=json.loads(lzma.decompress(f.read_bytes()))
    specs=contracts()
    assert data['contracts']==json.loads(raw(specs))
    programs=configured(src,extra)
    assert data['programs']=={k:signature(s)for k,s in programs.items()}
    rows=data['rows']
    assert set(rows)==set(programs)
    report=dict(archive=digest(f.read_bytes()),protocol=RULES,programs=data['programs'],tests=len(specs),
        repeats=len(list(specs)[::-23]),results={})
    before=rows['v87']
    for name,records in rows.items():
        assert records.keys()==before.keys()==specs.keys()
        def counts(fn):return account({k:x for k,x in records.items()if fn(k)},before)
        words={k:r for k,r in records.items()if k.endswith('/word')}
        equivalent=lambda k:k.removesuffix('word')+'digit'
        result=report['results'][name]=dict(sha256=digest(raw(records)),total=account(records,before),
            different_effects=sum(r['public']!=records[equivalent(k)]['public']for k,r in words.items()),
            different_states=sum(r['states']!=records[equivalent(k)]['states']for k,r in words.items()),
            by_panel={p:counts(lambda k:k.startswith(p+'/'))for p in ('initial','price','held','protected','event')},
            by_spelling={p:counts(lambda k:k.endswith('/'+p))for p in ('word','digit')},
            losses=sorted(k for k,r in records.items()if r['errors']and not before[k]['errors']))
        print(name,dict(result['total']),flush=True)
        assert not result['total']['changed_questions']
        if name=='expanded':
            assert not result['different_effects']and len(result['losses'])==40
            assert {k.split('/')[1]for k in result['losses']}=={'changed','refill'}
        elif name in ('priced','paired88','final88'):
            assert all(records[k]==before[k]for k in records if k.endswith('/digit')or k.startswith(('protected/','initial/','event/')))
            assert not any(result['total'][k]for k in ('new_errors','losses','changed_pass'))
            extra_steps={k:r['effort']['steps']-before[k]['effort']['steps']for k,r in records.items()
                if r['effort']['steps']>before[k]['effort']['steps']}
            expected={f'{panel}/{n}/mixed/direct/word':2 for panel in ('price/over','price/double','held/waiver')for n in NAMES}
            assert extra_steps==expected and result['total']['higher']==len(expected)
            assert all(before[k]['errors']==['unauthorized charge']and not records[k]['errors']for k in expected)
            result['extra_steps']=extra_steps
    if check:assert json.loads(g.read_bytes())==report
    else:g.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
def main():
    check=sys.argv[1]=='--archive'
    folder=J if check else Path(sys.argv[1])
    src=Path(sys.argv[2])if len(sys.argv)>2 else control()
    extra=sys.argv[3:]
    if not check:measure(folder,src,extra)
    review(folder,src,extra,check)
if __name__=='__main__':main()
