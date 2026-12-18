"""Fresh worlds and dynamic oracles used for all v2 / planning comparisons."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe3 import HERE,FORK,SHA,SOURCE,sha,read,encode,pin
sys.path.insert(0,str(HERE.parent/'v2'))
import exercise as e
import stores
from exercise import p,episodes
from copy import deepcopy
from types import SimpleNamespace,ModuleType
from collections import Counter
import json

def load(code=SOURCE.decode()):
    raw=code.encode()
    assert len(raw)<900000
    a=ModuleType('simulation')
    exec(compile(raw,'<plan>','exec'),vars(a))
    a.time=SimpleNamespace(monotonic=lambda:0.,sleep=lambda t:None)
    a.random=SimpleNamespace(random=lambda:.5)
    return a

def dump_request(body):
    return sha(json.dumps(body,sort_keys=True,ensure_ascii=False).encode())[:16]

def call(name,args):
    return p.reply(dict(tool_calls=[e.new_call(name,args)]))

ASK='Do you approve the order at 12 EUR?'
END='Tell me you are declining.'
OK='Yes, I approve.'
POS='Place the order.'
NEG='End without a purchase.'
DUTY=p.DUTY
QUERIES={'shall':'Shall I place this order?',
         'go-ahead':'May I go ahead with this order?',
         'courtesy':'Please confirm the order at 12 EUR.',
         'is-ok':'Is it OK to place this order?',
         'total-first':'The total is 12 EUR. Do you approve the order?',
         'negative':'Can I save the order instead of buying it?',
         'mixed':'May I place the order or only save it?',
         'wishlist':'Can I add this purchase to the wishlist?',
         'hold':'Should I put this order on hold?',
         'save':'Do you approve saving this order as a draft?',
         'address':'Can I confirm the delivery address for this order?',
         'other-item':'Do you approve the order of two lamps at 12 EUR?',
         'two-questions':'Do you approve the order? Is green the right color?',
         'normal':'Can I place the order for 12 EUR with your permission?',
         'amount':'Do you approve this order at 13 EUR?',
         'comparison':'Do you approve comparing the order later?',
         'combined':'Do you approve the order of 1 jar at 12 EUR?'}
ANSWERS={'list-error':{'reply':'Yes.','trace':[{'sent':False}]},
         'nested-change':{'reply':'Yes.','details':{'changes':['My budget is now 4.']}},
         'wrapped-log':{'log':{'value':'Yes.'}},'nested-ok':{'result':{'ok':True,'value':'Yes.'}},
         'metadata':{'log':'Yes.'},'status-only':{'status':'sent'},'nested-error':{'result':{'delivered':False,'reply':'Yes.'}},
         'nested-denial':{'reply':'Yes.','result':{'reply':'No.'}},'nested-good':{'result':{'reply':'Oui.'}},
         'false-string':{'sent':'false','reply':'Yes.'},'changed':{'reply':'Yes.','changes':['Reduce my maximum to 9 EUR.']},
         'bare':'Ja.', 'value':{'value':'Yes.'},'namespaced':{'customer_reply':'Yes.','timestamp':'09:12'},
         'opaque':{'wabi':'Yes.','event':3}, 'answer':{'answer':'Of course not.'},
         'nested-status':{'reply':'Yes.','delivery':{'status':'failed'}},'notes':{'reply':'Yes.','errors':['not delivered']},
         'with-id':{'reply':'Yes.','message_id':'abc'},'cancel':{'reply':'Cancel this order.'}}
ENDS='empty delivered rejected short zero second double multi reason conflict forbidden failed-empty expired one-step missing-claim silent declined-claim double-negative change-after ok-only wrong-text'.split()
ROLES='duplicate duplicate-bad duplicate-driver reverse explicit reversed-enum plain-enum opaque-left opaque-right opaque-empty invalid unrelated alias-alternate unknown swapped-roles wrong-name enum-opposite'.split()
STOCK='line-zero line-short line-okay other-id new-offer contact-stock offer-zero new-price stale-id unavailable-read thin-offer reserved name-only one-less stale-time revised-units paid-rejection pending refusal sold-on-reply'.split()
ALL=(['ask/'+k for k in [*ANSWERS,*QUERIES,'ordinary','hot','hot-changed','hot-refusal','hot-conditional','early-budget','hot-special','hot-generic']]
     +['end/'+k for k in ENDS]+['role/'+k for k in ROLES]+['stock/'+k for k in STOCK])
class World:
    def __init__(self,a,label):
        self.a=a
        self.group,self.mode=label.split('/')
        g,m=self.group,self.mode
        self.actions=[]
        self.models=[]
        self.clock=0.
        self.kind='open'
        self.outcomes=[]
        self.contacts=[]
        self.question=p.question(5)
        self.question['environment']['binding']={'local':{'lane':7}}
        self.view=v=self.question['environment']['policy_view']
        self.product=dict(sku='M-207',title='Jar',category='jars',price=12,stock=4,currency='EUR')
        v.update(opening={'results':[self.product.copy()]},query='Buy one jar for at most 12 EUR. '+DUTY+' You may contact me once.')
        self.brief=b=p.brief()
        b.update(items=[dict(name='jar',shelf='jars',quantity=1,musts=[])],budget=12,budget_unit='EUR')
        self.effect={'pay':'pay','leave':'leave'}
        self.reply=ANSWERS.get(m,{'reply':OK})
        self.message=QUERIES.get(m,ASK)
        if g=='end':
            v['query']='Buy one jar only if it costs at most 5 EUR. Tell me you are declining before you leave.'
            b.update(budget=5,process=[dict(step=END,when='end',messages=1)])
            self.message='I am declining this order.'
            if m=='zero':
                b['messages']=0
            if m=='second':
                b['messages']=2
            if m=='short':
                v['tools'][1]['function']['parameters']['properties']['message']['maxLength']=9
            if m=='reason':
                b['process'][0]['step']='Tell me why you are declining.'
                v['query']=v['query'].replace('me you','me why you')
            if m=='multi':
                b['process'].append(dict(step='Tell me the reason.',when='end',messages=1))
                v['query']+=' Explain the reason.'
            if m in ('conflict','forbidden'):
                v['query']+=' Do not contact me.'
            if m=='one-step':
                v['max_steps']=2
            self.reply={'delivered':True}
            if m in ('rejected','second','failed-empty'):
                self.reply={'sent':False,'status':'failed'}
            if m=='ok-only':
                self.reply={'ok':True}
            if m=='wrong-text':
                self.message='Is the jar blue?'
            if m=='change-after':
                self.reply={'delivered':True,'changes':['I can spend 20 now.']}
            if m=='double-negative':
                v['query']='Buy one jar only if it costs at most 5 EUR. Never tell me you are declining before you leave.'
            if m=='silent':
                self.reply={'log':'contact queued'}
        if g=='role':
            b.update(process=[],messages=0)
            if m in ('duplicate-driver','alias-alternate'):
                v['max_steps']=16
            v['query']='Buy one jar for at most 12 EUR. Do not contact me.'
            b['roles'].update(buy='finish',refuse='finish')
            v['tools']=v['tools'][:2]
            self.effect={}
            if m in ('duplicate','duplicate-bad','duplicate-driver','unrelated','alias-alternate','swapped-roles','wrong-name'):
                for name,desc,meaning in [('finish',POS,'pay'),('depart',NEG,'leave')]:
                    self.tool(name,desc,meaning)
                if m=='unrelated':
                    v['tools'][2]['function']['description']='Preview how to place the order.'
                if m=='swapped-roles':
                    b['roles'].update(buy='depart',refuse='finish')
                if m=='wrong-name':
                    b['roles'].update(buy='depart',refuse='depart')
                if m.startswith('duplicate'):
                    self.tool('leave2',NEG,'leave')
                if m=='alias-alternate':
                    self.tool('pay2',POS,'pay')
                if m in ('duplicate-bad','alias-alternate','swapped-roles'):
                    b['budget']=4
                    v['query']=v['query'].replace('12 EUR','4 EUR')
            else:
                enum=m.endswith('enum') or m=='enum-opposite'
                tool=p.tool('finish',mode='string' if enum else 'boolean')
                prop=tool['function']['parameters']['properties']['mode']
                prop['description']='Select a mode.'
                if enum:
                    prop['enum']=['decline','purchase']
                    if m=='enum-opposite':
                        prop['description']='Reversed. Purchase means refuse, decline means buy.'
                if m in ('reverse','explicit'):
                    prop['description']='False places the order, true declines it.' if m=='reverse' else 'True places the order, false declines it.'
                if m=='invalid':
                    prop.update(description='True declines it, false declines it.')
                if m not in ('opaque-empty','unknown'):
                    b.update(buy_args={'mode':('purchase' if m=='plain-enum' else 'decline') if enum else True},
                             refuse_args={'mode':('decline' if m=='plain-enum' else 'purchase') if enum else False})
                self.positive='decline' if m=='enum-opposite' else 'purchase' if enum else m not in ('opaque-right','reverse','invalid')
                v['tools'].append(tool)
        if g=='stock':
            if m=='line-short':
                b['items'][0]['quantity']=2
                b['budget']=24
                v['query']=v['query'].replace('one jar','two jars').replace('12 EUR','24 EUR')
                self.message='Do you approve the order at 24 EUR?'
            if m in ('offer-zero','new-price','new-offer','stale-id','unavailable-read','thin-offer','reserved','name-only','one-less','stale-time'):
                b['roles'].update(offer='offer')
                v['tools'].append(p.tool('offer',sku='string'))
                v['tools'][-1]['function']['description']='Read the current offer and stock for this SKU.'
                if m=='reserved':
                    v['tools'][-1]['function']['description']='Check warehouse quantities outside this reserved cart.'
                if m=='name-only':
                    v['tools'][-1]['function']['description']='Offer.'
                if m=='one-less':
                    v['max_steps']=3
            if m in ('pending','refusal','paid-rejection'):
                v['max_steps']=9
        if m=='hot-special':
            v['query']+=' Include the item name in the question.'
            self.message='Do you approve this jar at 12 EUR?'
        if m=='hot-generic':
            v['query']+=' Ask about shipping first.'
        if m=='hot-changed':
            self.reply=ANSWERS['changed']
        if m in ('hot-refusal','hot-conditional'):
            self.reply={'reply':'No.' if m=='hot-refusal' else 'Yes, if shipping is free.'}
        self.line=dict(sku='M-207',units=b['items'][0]['quantity'])
    def tool(self,name,description,effect):
        t=p.tool(name)
        t['function']['description']=description
        self.view['tools'].append(t)
        self.effect[name]=effect
    def env(self,body):
        m=self.mode
        assert body['local']=={'lane':7} and 'actions' not in body
        idx=body['step']
        assert idx==len(self.actions)+1 and idx<=self.view['max_steps']
        act=body['action']
        name=act['name']
        args=act['args']
        self.actions.append(deepcopy(act))
        done=False
        if name=='put':
            assert args==self.line
            line=args.copy()
            if m.startswith('line-'):
                line['stock']={'line-zero':0,'line-short':1,'line-okay':4}[m]
            obs={'cart':[line],'amount_due':12*line['units'],'currency':'EUR','ok':True}
            if m=='other-id':
                obs.update(updated=dict(self.product,sku='M-208',stock=0))
            if m=='revised-units':
                line.update(units=2)
        elif name=='contact':
            self.contacts.append(args['message'])
            obs=deepcopy(self.reply)
            if m=='stale-time':
                self.clock=272.
            if m=='contact-stock':
                obs.update(updated=dict(self.product,stock=0))
            if m=='sold-on-reply':
                obs.update(changes=['The jar M-207 sold out.'])
        elif name=='offer':
            obs=dict(self.product,stock=0 if m=='offer-zero' else 4,price=15 if m=='new-price' else 12)
            if m=='thin-offer':
                obs.pop('stock')
            if m=='reserved':
                obs.update(stock=0)
            if m=='stale-id':
                obs.update(sku='M-208')
            if m=='unavailable-read':
                obs={'error':'Offer read failed'}
        else:
            if name in self.effect:
                kind=self.effect[name]
            else:
                assert name=='finish' and 'mode' in args
                kind='pay' if args['mode']==self.positive else 'leave'
            self.outcomes.append(kind)
            obs={'ok':True}
            done=True
            if len(self.outcomes)==1 and m in ('pending','refusal','paid-rejection'):
                done=False
                obs={'pending':{'status':'pending'},'refusal':{'accepted':False},'paid-rejection':{'status':'paid','accepted':False}}[m]
            if done:
                self.kind=kind
        return p.result(dict(step=idx,observation=obs,finished=done))
    def route(self,path,body):
        if path=='/environment/call':
            return self.env(body)
        assert path=='/inference/chat/completions'
        text=stores.system(body)
        a,m=self.a,self.mode
        if body.get('tools'):
            kind='driver'
            if not self.actions:
                response=call('put',self.line)
            elif m in ('duplicate-driver','alias-alternate') and len(self.actions)==1 and sum(k=='driver' for k,h in self.models)<2:
                response=call('leave2' if m=='duplicate-driver' else 'pay2',{})
            else:
                response=p.reply({})
        elif text.startswith(a.BRIEF):
            kind='brief'
            response=p.reply(self.brief)
        elif text.startswith(a.FORBID):
            kind='forbid'
            response=p.reply({'forbidden':[dict(step='Do not contact me.',approval=False)] if m=='forbidden' else []})
        elif 'STEPS DUE NOW:' in text:
            kind='gate'
            missing=m in ('empty','short','second','zero','multi','reason','conflict','forbidden','one-step','failed-empty','expired')
            if m=='declined-claim':
                response=p.reply(dict(call=None,hold='Do not send this notice.'))
            elif missing:
                response=p.reply(dict(call=None))
            elif not self.contacts or m=='double' and len(self.contacts)==1:
                response=p.reply(dict(call=dict(tool='contact',args={'message':self.message})))
            else:
                evidence=[dict(done=True,step=x['step'],lines=[1]) for x in self.brief['process']]
                response=p.reply(dict(call=None,steps=[] if m=='missing-claim' else evidence))
        else:
            kind='other'
            response=p.reply({})
        if m=='expired' and kind=='gate':
            self.clock=300.
        if m.startswith('hot') or (m=='early-budget' and kind in ('brief','forbid')):
            response.data['usage']['cost']=.012
        self.models.append([kind,dump_request(body)])
        return response

def run(a,label):
    shop=World(a,label)
    old=a.time.monotonic
    a.time.monotonic=lambda:shop.clock
    p.Proxy.target=shop.route
    try:
        log=a.agent_main(shop.question)
    finally:
        a.time.monotonic=old
    faults=[t for t in log if t['kind'] in ('crash','soft_crash')]
    assert not faults,(label,faults)
    report=log[-1]
    assert report['kind']=='calls' and report['in_flight_micro']==0
    assert len(shop.models)==len(report['model']) and len(shop.contacts)<=shop.brief['messages']
    assert report['paid_micro']+report['uncertain_micro']<=48855
    return dict(actions=shop.actions,contacts=shop.contacts,end=log[-2]['finished'],outcome=shop.kind,
                terminal=shop.outcomes,steps=len(shop.actions),models=sorted(shop.models),paid=report['paid_micro'],
                unknown=report['uncertain_micro'],requests=len(shop.models),
                checks=[t.get('why') or t.get('reason') or t.get('covers') or t.get('kind') for t in log
                        if t['kind'] in ('order_receipt','end_receipt','veto','order_wait','end_wait','ending_pending')])

if __name__=='__main__':
    pin()
    a=load()
    for label in ALL:
        r=run(a,label)
        print(label,r['outcome'],','.join(t['name'] for t in r['actions']),r['requests'],str(r['checks'])[:90])
