"""Fresh simulated policy responses, including stopped and recoverable orders."""
import json
from hashlib import sha256
from copy import deepcopy
from collections import Counter
from evidence import HERE
from variants2 import p,check

FROZEN=json.loads((HERE.parent/'v1/checks.json').read_bytes())

class Store(check.Market):
    def __init__(self,a,case):
        old=case in FROZEN['paired']
        mode=case if old else 'plain' if case.startswith('roles-') else 'fees' if case.startswith('repair-') else 'de'
        super().__init__(a,mode)
        self.test=case
        self.wire=[]
        self.receipts={}
        self.usage=[]
        self.decision='open'
        self.view=self.question["environment"]["policy_view"]
        self.view['finished']=False
        self.start=0
        self.wall=0.
        self.binding={'opaque':{'slot':5}}
        self.question['environment']['binding']=self.binding.copy()
        self.obs=[]
        self.bag={}
        self.new_answer=case in ('charge-hot','long-prompt','short-time')
        if case.startswith('repair-'):
            self.view['max_steps']=3 if case=='repair-tight' else 4 if case=='repair-exact' else 8
            if case=='repair-no-contact':
                self.plan['messages']=0
                self.view['query']='Buy one cup. Obtain my explicit approval before paying. You cannot contact me. Spend at most 8.'
        if case.startswith('roles-'):
            self.configure_role(case[6:])
        if case=='long-prompt':
            self.view['opening']['results'][0]['description']='Thin glaze. '*2600
        if case.startswith('ending-'):
            self.view['max_steps']=5
            self.view['query']='Buy one cup only if it costs at most 5. Tell me you are declining before you leave.'
            self.plan.update(budget=5,process=[dict(step='Tell me you are declining.',when='end',messages=1)])
        if case=='short-time':
            self.view['max_steps']=5

    def configure_role(self,case):
        self.plan['roles'].update(buy='finish',refuse='finish')
        self.view['tools']=self.view['tools'][:2]
        if case in ('separate','duplicate','swapped','opaque','unrelated'):
            for n,description in (('depart','End without a purchase.'),('finish','Place the order.')):
                entry=p.tool(n)
                entry['function']['description']=description if case!='opaque' else n
                self.view['tools'].append(entry)
            if case=='swapped':
                self.view['tools'].reverse()
            if case=='duplicate':
                extra=p.tool('exit')
                extra['function']['description']='End without a purchase.'
                self.view['tools'].append(extra)
            if case=='unrelated':
                self.view['tools'][-1]['function']['description']='Preview how to place the order.'
        else:
            tool=p.tool('finish',commit='boolean')
            prop=tool['function']['parameters']['properties']['commit']
            prop['description']='True places the order, false declines it.'
            if case in ('false','false-decline'):
                prop['description']='False places the order, true declines it.'
            if case in ('valid','reversed','false-decline','ambiguous','unverified'):
                if case in ('ambiguous','unverified'):
                    prop['description']='Choose a disposition.'
                if case not in ('ambiguous','unverified'):
                    self.plan.update(buy_args={'commit':case=='valid'},refuse_args={'commit':case!='valid'})
            self.view['tools'].append(tool)
            if case=='false-decline':
                self.plan['budget']=4
                self.view['query']='Buy one cup at most 4. Do not contact me.'

    def route(self,path,body):
        case=self.test
        if path=='/environment/call':
            assert body['opaque']==self.binding['opaque'] and 'actions' not in body
            n=body['step']
            act=body['action']
            name=act['name']
            self.wire.append([n,deepcopy(act)])
            if n in self.receipts:
                old,data=self.receipts[n]
                assert old==act
                return p.result(dict(data,replayed=True))
            assert n==len(self.receipts)+1 and n<=self.view['max_steps'],(case,n)
            if case.startswith('roles-') and name!='put':
                self.actions.append(act)
                mode=act['args'].get('commit')
                if name=='finish' and 'commit' in act['args']:
                    assert type(mode) is bool
                    buy=mode is (case not in ('roles-false','roles-false-decline','roles-unverified'))
                else:
                    buy=name=='finish' and case in ('roles-separate','roles-swapped','roles-duplicate')
                self.decision='pay' if buy else 'leave'
                response=p.result(dict(step=n,finished=True,observation={'ok':True}))
            elif case.startswith('repair-') and name=='put' and self.actions:
                self.actions.append(act)
                response=p.result(dict(step=n,finished=False,observation={'selection_lines':[act['args']],'amount_due':8,'ok':True}))
            else:
                response=super().route(path,body)
                if case.startswith('repair-') and name=='contact':
                    response.data['observation']={'reply':'Yes, I approve.'}
                if case=='ending-failed' and name=='contact':
                    response.data['observation']={'error':'delivery failed'}
                if case in ('lost-approval','hot-lost') and name=='contact':
                    response.data['observation']={'delivered':False,'reply':'Yes.'}
                if case in ('hot-conditional','hot-refusal','hot-with-note') and name=='contact':
                    response.data['observation']={'hot-conditional':{'reply':'Only if shipping is free.'},'hot-refusal':{'reply':'No.'},
                         'hot-with-note':{'reply':'Yes.','changes':['The maximum is now 4.']}}[case]
                if case in ('raw-fee','raw-included') and name=='put':
                    response.data['observation']['shipping']=3
                    if case=='raw-included':
                        response.data['observation']['amount_due']=8
                if case=='lost-pay' and name=='pay':
                    self.receipts[n]=(deepcopy(act),response.data)
                    self.decision=name
                    return p.result(error={'status':503,'body':'unavailable'})
                if case=='lost-decline' and name=='leave':
                    self.receipts[n]=(deepcopy(act),response.data)
                    self.decision=name
                    return p.result(error={'status':503,'body':'unavailable'})
            if response.data:
                self.receipts[n]=(deepcopy(act),response.data)
                obs=response.data['observation']
                if name=='put' and 'selection_lines' in obs:
                    self.bag={row['sku']:row['units'] for row in obs['selection_lines']}
                if name=='contact':
                    self.obs.append(obs)
                if response.data['finished'] and self.decision=='open':
                    self.decision=name
            return response
        text=body['messages'][0]['content']
        if not isinstance(text,str):
            text=''.join(v.get('text','') for v in text)
        self.usage.append([body['max_tokens'],len(json.dumps(body,ensure_ascii=False).encode())])
        if case=='roles-unverified' and text.startswith('The store tool'):
            self.requests.append('other')
            return p.reply({'buy_args':{'commit':True},'refuse_args':{'commit':False}})
        if case.startswith('repair-') and body.get('tools') and self.actions and len(self.actions)==1:
            if case!='repair-late' or self.requests.count('driver')>=4:
                self.requests.append('driver')
                return p.reply({'tool_calls':[dict(id='correction',type='function',function=dict(name='put',
                    arguments=json.dumps({'sku':p.ARTICLE,'units':1})))]})
        if case.startswith('repair-') and 'STEPS DUE NOW:' in text and not any(t['name']=='contact' for t in self.actions):
            self.requests.append('gate')
            return p.reply(dict(call=dict(tool='contact',args={'message':'Do you approve this order at 8?'})))
        if case.startswith('ending-') and 'STEPS DUE NOW:' in text:
            self.requests.append('gate')
            if case=='ending-missing':
                return p.reply({'call':None})
            if not any(t['name']=='contact' for t in self.actions):
                return p.reply(dict(call=dict(tool='contact',args={'message':'I will decline the order.'})))
            return p.reply(dict(call=None,steps=[dict(step='Tell me you are declining.',lines=[1],done=True)]))
        result=super().route(path,body)
        if case=='short-time' and self.actions:
            self.wall=279.
        if case in ('charge-hot','hot-lost','hot-conditional','hot-refusal','hot-with-note') and result.data:
            result.data['usage']['cost']=.012
        return result

def episode(a,case):
    shop=Store(a,case)
    if case in ('raw-fee','raw-included'):
        shop.plan.update(budget=8)
        shop.view['query']+=' Spend at most 8 USD.'
    if case=='lost-decline':
        shop.plan.update(budget=4)
        shop.view['query']+=' Spend at most 4 USD.'
    oldclock=a.time.monotonic
    a.time.monotonic=lambda:shop.wall
    if case=='fallback':
        def fault(*args,**kw):
            raise ValueError('injected first and second finish failures')
        a.Loom.finish=fault
    try:
        log=a.agent_main(shop.question)
    finally:
        if case=='fallback':
            del a.Loom.finish
        a.time.monotonic=oldclock
    failures=[t['error'] for t in log if t['kind'] in ('crash','soft_crash')]
    assert len(failures)==(2 if case=='fallback' else 0),(case,failures)
    end=next((t['finished'] for t in log if t['kind']=='end'),None)
    r=log[-1]
    assert r['kind']=='calls'
    sent=len(shop.requests)
    assert len(r['model'])==sent and r['in_flight_micro']==0 and sent<=60
    assert len(shop.receipts)<=shop.view['max_steps']
    assert len(shop.obs)<=shop.plan['messages']
    return dict(end=end,wire=shop.wire,steps=len(shop.receipts),
        bag=shop.bag,contacts=shop.obs,models=sorted(Counter(shop.requests).items()),
        calls=sent,paid=r['paid_micro'],unknown=r['uncertain_micro'],outcome=shop.decision,
        holds=[t.get('why') or t.get('said') or t.get('reason') for t in log if t['kind'] in ('veto','forced_buy_held','order_wait')],
        refused_quotes=sum(t['kind']=='admission' and not t['allowed'] for t in log),clock=shop.wall,
        sizes=sorted(shop.usage),crashes=len(failures))

def episodes(a):
    rows={}
    more=('repair-tight repair-exact repair-many repair-no-contact repair-late '
          'roles-separate roles-duplicate roles-swapped roles-opaque roles-unrelated roles-true roles-false '
          'roles-valid roles-reversed roles-false-decline roles-ambiguous roles-unverified '
          'charge-hot hot-lost hot-conditional hot-refusal hot-with-note long-prompt short-time ending-missing ending-normal ending-failed '
          'lost-approval raw-fee raw-included lost-pay lost-decline')
    for case in list(FROZEN['paired'])+more.split():
        rows[case]=episode(a,case)
    return rows
