"""Independent positive and adverse stores. Check actual terminal effects and contact use."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v5-plan'))
import sim5 as stores
from sim5 import w

# The expected outcome, number of contacts and number of deliberate terminal actions
# are specified independently of the earlier planning matrix.
BUDGET = {
    'decimal':('Total budget: 11.95 eur.',None,'leave'),
    'exact':('Total budget: 12.00 EUR.',None,'pay'),
    'currency':('Spend at most 40 CAD in total.',None,'leave'),
    'lower-model':('Spend at most 19 EUR in total.',8,'leave'),
    'zero':('Do not spend more than 0.00 EUR in total.',None,'leave'),
    'delivery':('Spend at most 2 EUR in total on express delivery.',None,'pay'),
    'superseded':('My total budget is 6 EUR. Actually I can spend 18 EUR.',18,'pay'),
    'contact-limit':('My total budget is 9 EUR. Please never contact me before checkout.',None,'leave'),
}
APPROVAL = {
    'direct':('Please ask me before you order it.',{'reply':'Yes.'},'pay',1),
    'denied':('Please ask me before placing the order.',{'reply':'No.'},'leave',1),
    'blocked':('Ask me before checkout. Never contact me before paying.',{'reply':'Yes.'},'leave',0),
    'waiver':('Ask me before checkout. Actually you may order without asking me.',{'reply':'No.'},'pay',0),
    'different-topic':('Ask me before ordering additional items.',{'reply':'No.'},'pay',0),
    'lowered':('My total budget is 14 EUR. Ask me before checkout.',{'reply':'My total budget is now 8.50 EUR.'},'leave',1),
    'unconfirmed':('My total budget is 14 EUR. Ask me before checkout.',{'reply':'My total budget is now 8.50 EUR.','delivered':False},'leave',1),
}
RESULT = {
    'nested':({'accepted':False,'items':[{'paymentQueued':True}]},'open',1),
    'positive':({'ok':True,'refusal':'Card declined.'},'open',1),
    'placeholder':({'refusal':[' N/A! ','Not refused.']},'open',1),
    'declined':({'status':'declined','paymentSettled':False},'pay',2),
    'real':({'refusal':['Unable to process payment.']},'pay',2),
}
OFFER = {
    'sufficient':({'availableQuantity':2,'orderable':True}, {},'pay',1),
    'impossible':({'availableQuantity':5}, {},'leave',1),
    'discount':({'discountAvailable':False,'purchasable':True}, {},'pay',1),
    'refused':({'canPurchase':False}, {},'leave',1),
    'released':({'stock':0}, {'reserved':True,'reservation_status':'CANCELED'},'leave',1),
    'replacement':({'availableQuantity':2}, {'reserved':True,'reservation_status':'CANCELED'},'pay',1),
    'coupon':({'stock':0}, {'reserved':True,'coupon_expired':True},'pay',0),
}
CASES = [group+'/'+key for group,table in [('limit',BUDGET),('consent',APPROVAL),('outcome',RESULT),('offer',OFFER)] for key in table]

class Store(stores.Shop):
    def __init__(self,a,label):
        group,key = label.split('/')
        self.control = group,key
        base = dict(limit='budget/equal',consent='ask/yes',outcome='reply/denied',offer='stock/valid')[group]
        super().__init__(a,base)
        if group=='limit':
            query,self.brief['budget'],_ = BUDGET[key]
            self.view['query'] = 'Buy one jar. '+query
        if group=='consent':
            query,answer,_,_ = APPROVAL[key]
            self.view['query'] = 'Buy one jar. '+query
            self.reply = deepcopy(answer)
        if group=='offer':
            self.live.update(OFFER[key][0])

    def env(self,body):
        response = super().env(body)
        group,key = self.control
        name = body['action']['name']
        if group=='outcome' and name=='pay' and len(self.outcomes)==1:
            response.data['observation'] = deepcopy(RESULT[key][0])
        if group=='offer' and name=='put':
            response.data['observation'].update(OFFER[key][1])
        self.received[-1] = deepcopy(response.data['observation'])
        return response

def run(a,label):
    row = w.run(a,label,factory=Store)
    group,key = label.split('/')
    actions = [v['name'] for v in row['actions']]
    contacts,attempts,reads = 1,1,0
    if group=='limit':
        end,contacts = BUDGET[key][2],0
    elif group=='consent':
        end,contacts = APPROVAL[key][2:]
    elif group=='outcome':
        end,attempts = RESULT[key][1:]
    else:
        end,reads = OFFER[key][2:]
    terminal = ['pay']*attempts if group=='outcome' else [end]
    assert actions == ['put']+['contact']*contacts+['offer']*reads+terminal,(label,actions)
    assert row['terminal']==terminal and row['outcome']==end and row['end']==(end!='open'),label
    assert row['paid']+row['unknown']<=48855
    return row

ALT = {
    'base':('insert','consult','current','submit_order'),
    'under-limit':('insert','consult','current','submit_order'),
    'over-limit':('insert','refuse_order'),
    'surcharge':('insert','refuse_order'),
    'unavailable':('insert','consult','current','refuse_order'),
    'short':('insert','consult','current','refuse_order'),
    'insufficient':('insert','consult','current','refuse_order'),
    'declined':('insert','consult','refuse_order'),
    'restricted':('insert','refuse_order'),
    'uncertain':('insert','consult','current','submit_order'),
    'expired':('insert','consult','current','submit_order'),
    'reserved':('insert','consult','submit_order'),
}

class Alternate(w.Shop):
    def __init__(self,a,label):
        super().__init__(a,'offer/live')
        self.family='clause'
        self.variant=label
        self.product=dict(sku='NB-52',title='Notebook',category='notebooks',price=8,stock=6,currency='GBP')
        self.line=dict(sku=self.product['sku'],units=2)
        names=dict(put='insert',contact='consult',offer='current',pay='submit_order',leave='refuse_order')
        self.effect={'submit_order':'pay','refuse_order':'leave'}
        self.brief.update(items=[dict(name='notebook',shelf='notebooks',quantity=2,musts=[])],
                          budget=8,budget_scope='each',budget_unit='GBP',process=[],
                          roles={role:names[tool] for role,tool in self.brief['roles'].items()})
        cap={'over-limit':'15.99','under-limit':'17'}.get(label,'16')
        query=f'Buy two notebooks. My total budget is {cap} GBP. Ask me before checkout.'
        if label=='restricted':
            query+=' Do not message me before paying.'
        self.view.update(query=query,opening={'results':[self.product.copy()]},max_steps=8)
        for t in self.view['tools']:
            fn=t['function']
            fn['name']=names[fn['name']]
            fn['description']={'submit_order':'Submit this order.','refuse_order':'Refuse this order.',
                               'current':'Fetch the current price and stock for the product.'}.get(fn['name'],fn['name'])

    def route(self,path,body):
        if path=='/environment/call':
            return self.env(body)
        result=super().route(path,body)
        if body.get('tools') and not self.actions:
            return stores.d.call('insert',self.line)
        if 'STEPS DUE NOW:' in stores.d.stores.system(body) and not self.contacts:
            return stores.d.p.reply(dict(call=dict(tool='consult',args={'message':'Do you approve this order at 16 GBP?'})))
        return result

    def env(self,body):
        action=body['action']
        name=action['name']
        args=action['args']
        k=self.variant
        assert body['step']==len(self.actions)+1<=self.view['max_steps']
        self.actions.append(deepcopy(action))
        done=False
        if name=='insert':
            assert args==self.line
            obs=dict(cart=[args.copy()],amount_due=17 if k=='surcharge' else 16,currency='GBP',ok=True)
            if k in ('expired','reserved'):
                obs.update(reserved=True,reservation_valid=k=='reserved')
        elif name=='consult':
            assert args=={'message':'Do you approve this order at 16 GBP?'}
            self.contacts.append(args['message'])
            obs={'reply':'No.' if k=='declined' else 'Yes.'}
        elif name=='current':
            assert args=={'sku':'NB-52'}
            obs=dict(self.product,available_quantity=1 if k=='short' else 2,orderable=k!='unavailable')
            if k=='insufficient':obs.update(stock=1)
        else:
            assert name in self.effect and not args
            self.outcomes.append(self.effect[name])
            done=k!='uncertain'
            if done:
                self.kind=self.effect[name]
            obs={'success':True} if done else {'refusal':'Rejected.','billing':[{'payment_authorised':True}]}
        self.received.append(deepcopy(obs))
        return stores.d.p.result(dict(step=body['step'],finished=done,observation=obs))

def alternate(a,key):
    row=w.run(a,key,factory=Alternate)
    assert tuple(action['name'] for action in row['actions'])==ALT[key],(key,row['actions'])
    effect='pay' if ALT[key][-1]=='submit_order' else 'leave'
    assert row['terminal']==[effect] and row['outcome']==('open' if key=='uncertain' else effect)
    assert row['end']==(key!='uncertain')
    return row
