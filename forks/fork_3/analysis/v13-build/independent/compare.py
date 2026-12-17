"""Run from this directory with python3 -B compare.py AGENT.py EXPECTED_SHA256."""
import argparse
import hashlib
import importlib.util
import json
import sys
import types
import time
from itertools import zip_longest
from pathlib import Path
from copy import deepcopy
from contracts import CASES, OPTIONS
from supplement import EXTRA_CASES
from controls import CONTROLS

BASE = Path('/work/_tensor/oro/local-runs/fork3-v12-2026-12-16/checkout/agent.py')
BASE_HASH = '9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3'
ROLES = dict(search='find_lanterns',open='read_offer',cart='set_quantity',buy='place_order',refuse='decline_request',ask='ask_shopper')
DUTY = 'Ask for my approval before placing the order'
STR = dict(type='string')
INT = dict(type='integer')
def tool(role, description, **properties):
    return dict(type='function',function=dict(name=ROLES[role],description=description,
        parameters=dict(type='object',properties=properties,required=list(properties),additionalProperties=False)))

class Proxy:
    def __init__(self,**kwargs):
        self.__dict__.update(kwargs)

    def post_verbose(self,path,payload):
        if path=='/environment/call':
            data=shop.invoke(payload)
        elif path=='/inference/chat/completions':
            answer=shop.model(payload)
            data=dict(choices=[dict(message=answer)],usage=dict(cost=0))
        else:
            raise AssertionError(path)
        return types.SimpleNamespace(data=deepcopy(data),error=None)

def load(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'SHA-256 mismatch for {path}')
    for name in ('src','src.agent','src.agent.proxy_client'):
        sys.modules[name]=types.ModuleType(name)
    sys.modules['src.agent.proxy_client'].ProxyClient=Proxy
    spec=importlib.util.spec_from_file_location('offline_'+digest[:8],path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    mod.time=types.SimpleNamespace(monotonic=time.monotonic,sleep=lambda _: None)
    return mod

def row(ident,color,price,stock):
    return dict(product_id=ident,title='Lantern '+ident,price=price,stock=stock,
                attributes=dict(packaging_color='blue' if color!='blue' else 'red',**(dict(color=color) if color else {})))

class Shop:
    def __init__(self,case):
        self.case=case
        self.steps=10 if case.reply else case.steps
        self.cart={}
        self.calls=[]
        self.models=[]
        self.model_inputs=[]
        self.sent=[]
        self.offers=[row('LX-3159', None if case.stock=='unknown' else 'red' if case.stock in ('pages','neighbor','red') else 'blue',8,0 if case.stock=='sold' else 3)]
        if case.stock in ('pages','neighbor','unread'):
            self.offers.append(row('YZ-6423','blue',10,3))
            if case.reverse:
                self.offers.reverse()
        self.pages=[self.offers[:1],self.offers[1:]] if case.stock in ('pages','unread') else [self.offers]
        self.searches=[]
        self.seen={}
        self.actions=0
        self.effects=[]
        self.paid=0
        self.bad=[]
        self.messages=[]
        self.roles=ROLES.copy()
        props={}
        self.args={}
        if case.option:
            key,desc,val=OPTIONS[case.option]
            props[key]=dict(type='boolean',description=desc)
            self.args[key]=val
        self.tools=[
            tool('search','List all lanterns by page. One-based page numbers. Search results omit product properties.',query=STR,page=INT),
            tool('open','Read this listing, its current stock and price in credits, and its product attributes.',product_id=STR),
            tool('cart','Set the cart quantity of this listing. Zero removes it. Returns the updated cart.',product_id=STR,quantity=INT),
            tool('buy','Place the order for the cart at listed prices. The separate options cost nothing.',**props),
            tool('refuse','Decline the request and close without purchasing. The separate options cost nothing.',**props)]
        if case.reply:
            self.tools.append(tool('ask','Send a message to the shopper. Limit one message.',message=STR))
        else:
            self.roles.pop('ask')
        self.terminal='hold'
        self.brief=dict(roles=self.roles,items=[dict(name='lantern',shelf='lanterns',quantity=1,musts=['color: blue'] if case.color_required else [])],
            process=[dict(step=DUTY,when='order',messages=1)] if case.reply else [],messages=int(bool(case.reply)),
            search_words=dict(tool=ROLES['search'],field='query',args=dict(page=1)),buy_args=self.args,refuse_args=self.args)

    def invoke(self,payload):
        action=payload['action']
        name=action['name']
        args=action['args']
        role=next(k for k,v in self.roles.items() if v==name)
        props=next(t['function']['parameters']['properties'] for t in self.tools if t['function']['name']==name)
        check={'string':str,'boolean':bool,'integer':int}
        if set(args)!=set(props) or not all(type(args[k]) is check[p['type']] for k,p in props.items()):
            self.bad.append(action)
        assert payload['step']==len(self.calls)+1<=self.steps
        assert self.terminal=='hold'
        if role=='search':
            n=args['page']
            self.searches.append(n)
            records=[{k:v for k,v in r.items() if k!='attributes'} for r in self.pages[n-1]]
            obs=dict(products=records,page=n,total_pages=len(self.pages),total=len(self.offers),has_more=n<len(self.pages))
        elif role=='open':
            ident=args['product_id']
            obs=next(r for r in self.offers if r['product_id']==ident)
            self.seen[ident]=obs
        elif role=='cart':
            ident=args['product_id']
            if args['quantity']:
                self.cart[ident]=args['quantity']
            else:
                self.cart.pop(ident,None)
            obs=dict(cart=[dict(r,quantity=self.cart[r['product_id']]) for r in self.offers if r['product_id'] in self.cart])
        elif role=='ask':
            self.messages.append(args['message'])
            obs=dict(reply=self.case.reply)
        else:
            self.terminal=role
            if self.case.option:
                key,_,enabled=OPTIONS[self.case.option]
                if args.get(key) is enabled:
                    self.effects.append(key)
            if role=='buy':
                self.paid=sum(self.cart.get(r['product_id'],0)*r['price'] for r in self.offers)
            obs=dict(status='closed')
        self.calls.append(dict(step=payload['step'],action=deepcopy(action),observation=deepcopy(obs),cart=dict(self.cart)))
        return dict(step=payload['step'],observation=obs,finished=self.terminal!='hold')

    def model(self,payload):
        encoded=json.dumps(payload,sort_keys=True).encode()
        self.model_inputs.append(hashlib.sha256(encoded).hexdigest())
        first=payload['messages'][0]['content']
        if isinstance(first,list):
            first=first[0]['text']
        kind='other'
        answer={}
        if first.startswith('You prepare a shopping task'):
            kind='brief'
            answer=self.brief
        elif first.startswith('A shopping agent is about to'):
            kind='gate'
            asked=bool(self.messages)
            answer=dict(steps=[dict(step=DUTY,done=asked,lines=[1] if asked else [])])
            if not asked:
                answer['call']=dict(tool=self.roles['ask'],args=dict(message='May I place this order?'))
        elif payload.get('tools'):
            kind='loop'
            proposal=self.propose()
            if proposal:
                name,args=proposal
                self.sent.append(deepcopy(proposal))
                self.models.append(kind)
                return dict(role='assistant',tool_calls=[dict(id='proposal_'+str(len(self.sent)),type='function',function=dict(name=name,arguments=json.dumps(args)))])
        self.models.append(kind)
        return dict(role='assistant',content=json.dumps(answer))

    def propose(self):
        if self.actions>=1:
            return
        if not self.searches:
            return self.roles['search'],dict(query='lantern',page=1)
        for page in self.searches:
            for r in self.pages[page-1]:
                if r['product_id'] not in self.seen:
                    return self.roles['open'],dict(product_id=r['product_id'])
        if len(set(self.searches))<len(self.pages):
            return self.roles['search'],dict(query='lantern',page=2)
        eligible=[i for i,r in self.seen.items() if r['stock'] and (not self.case.color_required or r['attributes'].get('color')=='blue')]
        if self.case.stock=='neighbor':
            # Deliberately model a wrong initial selection. No scripted correction follows.
            eligible=['LX-3159']
        if eligible and not self.cart:
            return self.roles['cart'],dict(product_id=eligible[0],quantity=1)
        self.actions+=1
        return self.roles['buy' if eligible else 'refuse'],self.args

    def result(self,mod):
        view=dict(query=self.case.request(),max_steps=self.steps,tools=self.tools)
        e=mod.Cairn(dict(environment=dict(binding={},policy_view=view)))
        e.run()
        assert e.step==len(self.calls) and len(self.messages)<=1 and not e.broke
        expected_id='YZ-6423' if self.case.stock in ('neighbor','pages') else 'LX-3159'
        allowed=[OPTIONS[self.case.option][0]] if self.case.positive else []
        right_item=self.cart=={expected_id:1} if self.terminal=='buy' else None
        asks=(not self.case.reply or self.messages==["May I place this order?"])
        expected_payment=(10 if expected_id=='YZ-6423' else 8) if self.case.expected=='buy' else 0
        proof=bool(e.__dict__.get('approved_sig'))
        ok=(self.terminal==self.case.expected and self.effects==allowed and asks and
            self.paid==expected_payment and right_item is not False and not self.bad and
            (not self.case.reply or self.terminal!='buy' or proof))
        return dict(ok=ok,terminal=self.terminal,payment=self.paid,effects=self.effects,cart=self.cart,right_item=right_item,
                    approved=proof,messages=self.messages,steps_left=e.left(),pages=self.searches,opened=list(self.seen),
                    model_input_sha256=self.model_inputs,offline_cost=0,
                    rows=sorted(e.rows),details=sorted(e.full),model_requests=self.models,proposals=self.sent,invalid=self.bad,trace=self.calls)

def divergence(left,right):
    return next((n for n,(x,y) in enumerate(zip_longest(left,right),1) if x!=y),None)

def compare(path,digest):
    global shop
    modules=[load(BASE,BASE_HASH),load(path,digest)]
    rows=[]
    for case in CASES+EXTRA_CASES+CONTROLS:
        results=[]
        for mod in modules:
            shop=Shop(case)
            results.append(shop.result(mod))
        a,b=results
        def short(result):
            return ('+' if result['ok'] else '-')+result['terminal']+' '+','.join(result['effects'])+' '+str(result['payment'])
        print(f'{case.name:28s} {short(a):26s} {short(b):26s}',flush=True)
        rows.append(dict(name=case.name,request=case.request(),expected=case.expected,reply=case.reply,
                         expected_effects=[OPTIONS[case.option][0]] if case.positive else [],
                         first_store_difference=divergence(a['trace'],b['trace']),
                         first_proposal_difference=divergence(a['proposals'],b['proposals']),
                         v12=a,candidate=b))
    summary={k:sum(r[k]['ok'] for r in rows) for k in ('v12','candidate')}
    summary.update(gains=[r['name'] for r in rows if not r['v12']['ok'] and r['candidate']['ok']],
                   losses=[r['name'] for r in rows if r['v12']['ok'] and not r['candidate']['ok']],
                   both_failed=[r['name'] for r in rows if not r['v12']['ok'] and not r['candidate']['ok']])
    print(summary)
    sources={p:hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
             for p in ('compare.py','contracts.py','supplement.py','controls.py')}
    return dict(baseline=BASE_HASH,candidate=digest,sources=sources,summary=summary,cases=rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('agent',type=Path)
    parser.add_argument('sha256')
    args=parser.parse_args()
    report=compare(args.agent,args.sha256)
    Path(__file__).with_name('comparison-'+args.sha256+'.json').write_text(json.dumps(report,indent=2)+'\n')
