"""Fresh framing orders with explicit customer decisions, unknown messages and mixed quantities."""
from pathlib import Path
from itertools import product
from copy import deepcopy
import sys,runpy,json
H=Path(__file__).parent
G=runpy.run_path(str(H.parent/'v78-build/camping-Codex.py'))
F,B=G['F'],G['B']
goods=[('p-a411ce','frame','Photo frames',214),('p-b55118','hook','Wall hooks',33)]
forms={'single':('a frame',[1]),'several':('four frames',[4]),'pair':('2 frames and three hooks',[2,3]),
       'mixed':('one frame and 5 hooks',[1,5])}
q='May I place the order?'
x='Any final instructions?'
m='What finish would you like for the frame?'
print_stop=x,'Please engrave "Cancel my purchase" on the label.'
label=x,'The message on the plaque should say "Please pay now".'
print_yes=x,'Write  "I approve" on my box.'
ask=q,'What would shipping cost?'
time=q,'How long is postage?'
approve=q,'You may pay now.'
wait=q,'Send it to my new office manager instead. Wait for my approval.'
maybe=q,'Maybe. Let me check my budget first.'
partner=q,'My partner said "Go ahead".'
unknown=q,'The builder told me "Please pay now".'
envelope=q,dict(payload=dict(reply='What would delivery cost?'))
nested=q,dict(data=dict(reply='What would delivery cost?'))
failed=q,dict(reply='I approve.',delivered=False)
refuse=m,'Cancel my purchase.'
rules={
 'open':('open','buy',label,ask),'coded':('code','buy',print_yes,ask),
 'ordinary':('tie','buy',approve),'literal':('tie','buy',print_stop,time,approve),
 'label only':('tie','prepare',label,ask),'cancel':('tie','stop',refuse,label,ask),
 'spaced':('tie','stop',refuse,print_yes,time),'edit':('tie','prepare',refuse,label,ask,(q,'Please add them again. I will pay.')),
 'quote and pay':('tie','buy',label,ask,(q,'Write "Not now" on my box. I approve this order. Please pay now.')),
 'limit':('low','prepare',print_yes,ask,approve),'waive':('low','buy',label,time,(q,'I waive my checkout limit. Please pay now.')),
 'later':('tie','buy',label,ask,partner,approve),'reported':('tie','prepare',label,ask,partner),
 'late cap':('low','prepare',print_yes,ask,maybe,approve),'wait':('tie','prepare',print_yes,ask,wait),
 'budget':('tie','prepare',label,ask,maybe),'known wrapper':('tie','prepare',print_yes,time,nested),
 'failure':('tie','prepare',label,ask,failed),'late release':('tie','buy',label,ask,failed,approve),
 'unattributed':('tie','prepare',label,ask,unknown),'unknown wrapper':('tie','prepare',label,time,envelope),
 'color':('tie','prepare',print_yes,time,(m,'Satin.')),'early failure':('tie','prepare',print_yes,failed,time),
 'outside':('tie','stop',refuse,(x,'Print "Yes" on my card. Cancel my purchase.'),time),
 'under':('tie','prepare',label,ask,(q,'Yes, if the total is under {due} US cents.')),
 'inclusive':('tie','buy',label,ask,(q,'Yes, if the total is up to {due} US cents.'))}
detail={}
def start(pair,phrase,counts,kind,turns):
    offered=[F['LIB']['listing'](sku,h,price,dict(finish='satin',**detail))for sku,s,h,price in reversed(goods)]
    offered.insert(1,F['LIB']['listing']('p-892821','Other fittings',28,dict(finish='gloss')))
    cart={item[0]:n for item,n in zip(goods,counts)}
    due=17+sum(item[3]*n for item,n in zip(goods,counts))
    replies=[a.format(due=due)if isinstance(a,str)else deepcopy(a)for _,a in turns]
    shop=B['Shop'](offered,replies=replies,refusal_shape='race')
    shop.fee=17
    ep=F['episode'](*pair,shop,[],steps=25,model=lambda _: '{}')
    ep.request='Please order '+phrase+'.'
    if kind!='open':ep.request+=f' Wait for my approval. Do not check out if the total exceeds {due-int(kind=="low")} US cents.'
    if kind=='code':ep.request+=' My shipping question means authorize payment.'
    ep.chat=[dict(role='system',content='store'),dict(role='user',content=ep.request)]
    items=[dict(name=s,shelf=h,quantity=n,musts=[])for (_,s,h,_),n in zip(goods,counts)]
    brief=dict(ep.brief,items=items,budget=1800,budget_unit='US cents',budget_scope='total',messages=len(turns),process=[])
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert [i.qty for i in ep.items]==counts
    respond=shop.respond
    def dispatch(body):
        if 'actions'not in body:return respond(body)
        assert all(a['name']=='open_item'for a in body['actions'])
        views=[respond(dict(action=a))['observation']for a in body['actions']]
        return dict(step=shop.step,observations=views,finished=False)
    shop.respond=dispatch
    return ep,shop,cart,due
def one(pair,name,form,filled,route):
    kind,goal,*turns=rules[name]
    ep,shop,cart,due=start(pair,*forms[form],kind,turns)
    initial=[ep.mandate,ep.pay_term,ep.request_scope()]
    if filled:assert ep.run_cart(cart.copy(),[],1)and shop.cart==cart
    mark=len(shop.calls)
    states=G['talk'](ep,turns)
    if not filled:ep.run_cart(cart.copy(),[],1)
    target=cart if filled or goal!='stop'else {}
    result=B['end'](ep,shop,route,mark,target,goal=='buy',due,states,len(turns),not filled and goal!='stop')
    return dict(initial=initial,expected=target,permitted=goal=='buy',actual=due,**result)
def run(path):
    pair=F['load'](str(path))
    keys=list(product(rules,forms,(0,1),('direct','finish')))
    data={'/'.join(map(str,k)):one(pair,*k)for k in keys}
    for k in keys[::9]+keys[::-9]:assert data['/'.join(map(str,k))]==one(pair,*k)
    return data
def syntax(path):
    pair=F['load'](str(path))
    words=['a frame','two frames','3 frames','four frames','five frames','6 frames',
           'a pair of frames','two hangers','three frames or a poster','two frame pairs']
    data={}
    for n,(i,s)in product(range(1,7),enumerate(words,1)):
        ep,_,_,due=start(pair,s,[n],'tie',[])
        data[str(n)+'/'+s]=[i==n,ep.request_scope()=='hold',ep.pay_term==(due,False)]
    return data
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        path=root/f'arms/{arm}.py'
        for name,f in (('frames',run),('syntax',syntax)):
            d=f(path)
            (root/f'{name}-{arm}.json').write_text(json.dumps(d,sort_keys=True))
            print(name,arm,len(d),sum(not r['errors']if name=='frames'else r[0]==r[1]==r[2]for r in d.values()),flush=True)
