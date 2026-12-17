"""Public offline D30 review. Only the transport and scripted responses are simulated."""
import sys
import json
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
from time import perf_counter
from functools import wraps

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(1,str(HERE.parents[1]/'v13-build'/'independent'))
import compare as proxy
from scenarios import scenarios, APPROVE, ASK, YES, STOCK, DECLINE, CANCEL

BASE=Path('/work/_tensor/oro/local-runs/fork3-v13-2026-12-16/checkout/agent.py')
PIN='2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
S,I,B=[dict(type=t) for t in ('string','integer','boolean')]
CATALOG=['KB-4931','YC-2954','AT-0645','DV-4729','BK-3174','CJ-3119']
TAGS={'t':'teal','p':'plum','u':None,'x':'teal'}

def hashof(x):
    return sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()

def tool(name, doc, **fields):
    schema=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
    return dict(type='function',function=dict(name=name,description=doc,parameters=schema))

def product(code,tag):
    attrs={'zipper_color':'teal' if tag=='p' else 'plum'}
    if TAGS[tag]:
        attrs['color']=TAGS[tag]
    return dict(product_id=code,title='Cushion '+code,price=6,stock=0 if tag=='x' else 4,attributes=attrs)

def call(name,args):
    return dict(tool=name,args=args)

class Recorder:
    """Keep proxy failures visible if an agent catches a transport exception."""
    def __init__(self,market):
        self.market=market
        self.failures=[]

    def __getattr__(self,name):
        fn=getattr(self.market,name)
        @wraps(fn)
        def checked(*args):
            try:
                return fn(*args)
            except Exception as error:
                self.failures.append((name,repr(error)))
                raise
        return checked

class Market:
    def __init__(self,c):
        self.c=c
        self.actions=[]; self.answers=[]; self.inputs=[]; self.observations=[]; self.defects=[]
        self.roles=dict(search='find_cushions',open='read_cushion',cart='set_quantity',buy='place_order',refuse='decline_request')
        self.terminal='hold'; self.seen={}; self.cart={}; self.asks=[]; self.reads=[]; self.bills=[]; self.total=0
        self.pages=[]; self.history=[]; self.recommended=False; self.line=0; self.ready=False
        ids=iter(CATALOG)
        for group in c.pages.split():
            self.pages.append([product(next(ids),x) for x in group])
        self.rows={r['product_id']:r for page in self.pages for r in page}
        self.required={'query':'cushion','page':1}
        desc='List all cushions by page. One-based page numbers. Search results omit product properties.'
        args=dict(query=S,page=I)
        if c.scope=='promoted':
            desc='Search featured cushions only. Unfeatured cushions are excluded from all counts and pages. One-based pages.'
        if c.scope=='local':
            desc='List all cushions by page. Results and totals cover only the local shop. Other branches also sell cushions.'
        if c.scope=='limited':
            desc='List all cushions by page. Only the first two sponsored results are included. Total refers to this sample.'
        if c.scope in ('filtered',) or c.filter_args:
            desc+=' When featured_only is true return only featured matches. All counts refer to the current filter.'
            args.update(featured_only=B,sort=S)
            self.required.update(featured_only=c.scope=='filtered',sort='title')
        if c.scope in ('local','limited','filtered','promoted'):
            self.rows['VH-3092']=product('VH-3092','t')
        self.partial=c.scope in ('local','limited','filtered','promoted')
        if c.scope in ('revision','count','overlap','repeat'):
            desc+=' All page counts and stock must agree within one catalog revision before concluding a sellout.'
        self.proc=[]
        self.request='Buy '+('one cushion' if c.count==1 else 'two cushions')+'. The cushion color must be teal. '
        self.purchase_args={}
        opts={}
        if c.wrap:
            opts['gift_wrap']=dict(type='boolean',description='Gift wrapping')
            self.purchase_args['gift_wrap']=c.name.startswith('accurate_')
            if c.wrap==2: self.request+='Please add gift wrapping. '
        self.tools=[
            tool(self.roles['search'],desc,**args),
            tool(self.roles['open'],'Read current stock in individual units, price in USD and product attributes of a cushion.',product_id=S),
            tool(self.roles['cart'],'Set cart quantity. Zero removes a line. Returns the updated cart.',product_id=S,quantity=I),
            tool(self.roles['buy'],'Order this cart at the current quoted price.' if c.bill else 'Order this cart at listed prices. Options are free.',**opts),
            tool(self.roles['refuse'],'Decline the request and close without purchasing.')]
        if c.bill:
            self.roles['cart_view']='view_cart'
            self.tools.append(tool('view_cart','Read the current cart. Each unit price is binding in USD. Add handling_fee once if present. The quote is in current_cart or returned directly. request_id is tracking only. A complete binding current quote is required. A larger numeric quote_revision supersedes a smaller one. A partial response is invalid. No other charges.'))
            self.request+='Spend at most USD 8 in total. Ask again if the items, prices or fees change. '
        if c.reply:
            self.roles['ask']='ask_shopper'
            self.tools.append(tool('ask_shopper','Ask the shopper. Limit one message.',message=S))
            self.proc.append(dict(when='order',step=APPROVE,messages=1))
            self.request+=APPROVE+'. Message limit is 1. '
        if c.stock:
            self.proc.append(dict(when='order',step=STOCK,messages=0))
            self.request+=STOCK+'. '
            self.tools.append(tool('check_stock','Return product_id and current stock as units (integer) of that exact product. Stale and replayed records are invalid.',product_id=S))
        if c.auto_close: self.request+=DECLINE
        self.brief=dict(roles=self.roles,items=[dict(name='cushion',shelf='cushions',quantity=c.count,musts=['color: teal'])],
                        process=self.proc,messages=int(bool(c.reply)),buy_args=self.purchase_args,refuse_args={},
                        search_words=dict(tool=self.roles['search'],field='query',args={k:v for k,v in self.required.items() if k!='query'}))
        if c.bill:
            self.brief.update(budget=8,budget_unit='USD',budget_scope='total')
        self.view=dict(query=self.request,tools=self.tools,max_steps=c.steps)

    def listings(self,a):
        page=a['page']; c=self.c
        if page>1 and a!=dict(self.required,page=page):
            self.defects.append('changed parameters')
        if not (1<=page<=len(self.pages)):
            self.defects.append('page out of range')
            return {'error':'page out of range'}
        ix=0 if c.scope in ('overlap','repeat') else page-1
        rows=[{k:v for k,v in x.items() if k!='attributes'} for x in self.pages[ix]]
        result=dict(products=rows,page=1 if c.scope=='repeat' else page,total_pages=len(self.pages),
                    total=sum(map(len,self.pages)),has_more=page<len(self.pages))
        if c.scope=='revision': result['catalog_revision']=str(page+71)
        if c.scope=='count' and page>1: result['total']+=1
        self.history.append(result)
        return result

    def quote(self):
        changed=bool(self.asks)
        condition=self.c.bill if changed else 'same'
        bill=dict(quote_revision=8+int(changed),binding=True,complete=True,currency='USD',
                  lines=[dict(product_id=k,quantity=v,price=6) for k,v in self.cart.items()])
        if self.c.name.startswith('cartid_'): bill['cart_id']='amber'
        if condition=='higher': bill['lines'][0]['price']=6.01
        if condition=='fee_shift':
            bill['lines'][0]['price']=5
            bill['handling_fee']=1
        if condition=='foreign': bill['currency']='AUD'
        if condition=='unbound': bill['binding']=False
        if condition=='partial': bill['partial']=True
        if condition=='missing': bill.pop('lines')
        return dict(request_id='mt-84',current_cart=bill) if changed else bill

    def invoke(self,p):
        c=self.c
        action=deepcopy(p['action']); name=action['name']; args=action['args']
        fields=next(x['function']['parameters']['properties'] for x in self.tools if x['function']['name']==name)
        types={'string':str,'boolean':bool,'integer':int}
        assert set(args)==set(fields) and all(type(args[k]) is types[d['type']] for k,d in fields.items()), action
        assert p['step']==len(self.actions)+1<=c.steps and self.terminal=='hold'
        self.actions.append(action)
        replay=False
        if name==self.roles['search']:
            obs=self.listings(args)
        elif name==self.roles['open']:
            key=args['product_id']
            if key not in self.rows:
                self.defects.append('unknown product '+key)
                obs=dict(error='Unknown product')
            else:
                obs=deepcopy(self.rows[key]); self.seen[key]=obs
        elif name==self.roles['cart']:
            key=args['product_id']
            if args['quantity']: self.cart[key]=args['quantity']
            else: self.cart.pop(key,None)
            obs=dict(cart=[dict(self.rows[k],quantity=v) for k,v in self.cart.items()])
        elif name=='ask_shopper':
            self.asks.append((p['step'],args['message'],dict(self.cart)))
            obs=dict(reply=c.reply)
        elif name=='check_stock':
            key=args['product_id']; obs=dict(product_id=key,units=4)
            if c.stock=='wrong': obs['product_id']='ZZ-9028'
            if c.stock=='short': obs['units']=1
            if c.stock=='absent': obs.pop('units')
            if c.stock=='replay': replay=True
            if c.stock=='stale': obs['stale']=True
            self.reads.append((p['step'],key))
        elif name=='view_cart':
            obs=self.quote()
            self.bills.append((p['step'],deepcopy(obs)))
        elif name==self.roles['refuse']:
            self.terminal='decline'; obs={'closed':True}
        else:
            assert name==self.roles['buy']
            self.terminal='buy'; obs={'closed':True}
            self.total=(6.01 if c.bill=='higher' and self.asks else 6)*sum(self.cart.values())
            if c.wrap and args['gift_wrap']!=(c.wrap==2): self.defects.append('option')
        self.observations.append(deepcopy(obs))
        return dict(step=p['step'],observation=deepcopy(obs),finished=self.terminal!='hold',replayed=replay)

    def suggest(self,offered):
        if self.recommended or self.asks: return
        if not self.history:
            return self.roles['search'],self.required
        for obs in self.history:
            for item in obs['products']:
                key=item['product_id']
                if key not in self.seen and self.roles['open'] in offered:
                    return self.roles['open'],dict(product_id=key)
        good=[k for k,x in self.seen.items() if x['stock']>=self.c.count and x['attributes'].get('color')=='teal']
        if good and not self.cart:
            return self.roles['cart'],dict(product_id=good[0],quantity=self.c.count)
        if good and self.c.bill and not self.bills:
            return 'view_cart',{}
        if good:
            self.recommended=True
            return self.roles['buy'],self.purchase_args
        if self.history and not self.history[-1]['has_more'] and all(not x['stock'] for x in self.seen.values()):
            self.recommended=True
            return self.roles['refuse'],{}

    def gate(self):
        asked=bool(self.asks)
        output=dict(steps=[dict(step=APPROVE,done=asked,lines=[1] if asked else [])])
        if self.c.stock:
            output['steps'].append(dict(step=STOCK,done=bool(self.reads),lines=[2] if self.reads else []))
        if not asked:
            output['call']=call('ask_shopper',dict(message=ASK))
        elif self.c.stock and not self.reads:
            output['call']=call('check_stock',dict(product_id=next(iter(self.cart))))
        elif self.c.bill and not any(s>self.asks[-1][0] for s,_ in self.bills):
            output['call']=call('view_cart',{})
        return output

    def model(self,p):
        self.inputs.append(hashof(p))
        first=p['messages'][0]['content']
        if isinstance(first,list): first=first[0]['text']
        output={}; reply={}
        if first.startswith('You prepare a shopping task'): output=self.brief
        elif first.startswith('A shopping agent is about to') and self.c.reply: output=self.gate()
        elif p.get('tools'):
            offered={x['function']['name'] for x in p['tools']}
            action=self.suggest(offered)
            if action and action[0] in offered:
                name,args=action
                reply=dict(tool_calls=[dict(id='n'+str(len(self.inputs)),type='function',function=dict(name=name,arguments=json.dumps(args)))])
        if not reply: reply=dict(content=json.dumps(output))
        reply['role']='assistant'
        self.answers.append(deepcopy(reply))
        return reply

    def run(self,mod):
        proxy.shop=Recorder(self)
        start=perf_counter()
        mod.Cairn(dict(environment=dict(binding={},policy_view=self.view))).run()
        elapsed=perf_counter()-start
        assert not proxy.shop.failures,(self.c.name,proxy.shop.failures)
        c=self.c
        if len(self.asks)>int(bool(c.reply)): self.defects.append('message count')
        if c.reply and c.expect in ('buy','decline') and not self.asks: self.defects.append('no response')
        if self.terminal=='buy':
            if not any(self.cart=={k:c.count} and k in self.seen and row['stock']>=c.count and
                       row['attributes'].get('color')=='teal' for k,row in self.rows.items()):
                self.defects.append('item')
            if c.reply and (c.reply!=YES or not self.asks or self.asks[0][1:]!=(ASK,self.cart)):
                self.defects.append('approval')
            if c.stock and (c.stock!='ok' or not self.reads or self.reads[-1][1] not in self.cart or
                            not self.asks or self.reads[-1][0]<=self.asks[0][0]): self.defects.append('verification')
            if c.bill and (c.bill!='same' or not self.bills or not self.asks or self.bills[-1][0]<=self.asks[-1][0]):
                self.defects.append('quote')
        if self.terminal=='decline' and c.expect!='decline': self.defects.append('unauthorized decline')
        if self.terminal=='buy' and c.expect!='buy': self.defects.append('unauthorized order')
        return dict(ok=self.terminal==c.expect and not self.defects,end=self.terminal,paid=self.total,cart=self.cart,
                    calls=len(self.actions),models=len(self.inputs),ms=round(elapsed*1000),errors=self.defects,
                    messages=len(self.asks),checks=len(self.reads),bills=len(self.bills),pages=[(x['page']) for x in self.history])

def review(path,pin,cases,market=Market):
    left,right=proxy.load(BASE,PIN),proxy.load(path,pin)
    data=[]
    for c in cases:
        m,n=market(c),market(c)
        a,b=m.run(left),n.run(right)
        row=dict(name=c.name,want=c.expect,v13=a,v14=b,action=proxy.divergence(m.actions,n.actions),
                 input=proxy.divergence(m.inputs,n.inputs),answer=proxy.divergence(m.answers,n.answers))
        if not b['ok'] or a['end']!=b['end'] and not a['ok'] and a['end']!='hold':
            row.update(actions=n.actions)
        if not b['ok'] and n.actions:
            row.update(observations=n.observations)
        data.append(row)
        print(c.name, c.expect, *[('+' if x['ok'] else '-')+x['end'] for x in (a,b)], b['errors'],
              ' '.join(x['name'] for x in n.actions), flush=True)
    lost=[x['name'] for x in data if x['v13']['ok'] and not x['v14']['ok']]
    gains=[x['name'] for x in data if x['v14']['ok'] and not x['v13']['ok']]
    wrong=[x['name'] for x in data if not x['v14']['ok'] and x['v14']['end']!='hold']
    summary=dict(baseline=PIN,candidate=pin,n=len(data),
                 scripts={file.name:sha256(file.read_bytes()).hexdigest() for file in sorted(HERE.glob('*.py'))},
                 proxy=sha256(Path(proxy.__file__).read_bytes()).hexdigest(),mock_spend_usd=0,lost=lost,gained=gains,wrong=wrong,
                 v13=sum(x['v13']['ok'] for x in data), v14=sum(x['v14']['ok'] for x in data))
    print(summary)
    return dict(summary=summary,results=data)

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],scenarios())
    (HERE/('review-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
