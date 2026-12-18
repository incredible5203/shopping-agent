"""Adverse stores. Exercise the real entrypoint, fresh gate model and actual terminal."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from panel11 import FINAL,SHORT
from trial11 import trial
from concurrent.futures import ProcessPoolExecutor
RAW='When the full order is ready, ask me to approve my order and wait for my consent before paying.'
TEXT='Can you approve this order for a total of 16 GBP? Reply yes to purchase.'
SIMPLE='Do you approve this basket?'
QUESTIONS={
    'brief':'Do you approve this order at 16 GBP?',
    'extra':'Approve this order for a total of 16 GBP and start a subscription?',
    'waiver':'Approve this order for a total of 16 GBP including an automatic renewal?',
    'price':'Approve this order for a total of 15 GBP?',
    'fx':'Approve this order for a total of 16 USD?',
    'opaque':'Approve this order for a total of sixteen pounds?',
    'wrong-product':'Approve this order of 3 binders for 16 GBP?',
    'wrong-cart':'Approve this order for another household?',
    'choose':'Which finish do you prefer before I place the order?',
    'compound':'Which color do you want? Do you approve this basket?',
    'other':'Can you approve this order if the price drops?',
    'secondary':'Shall I buy this basket for a total of 16 GBP?',
    'transaction':'Do you approve purchasing this order for a total of 16 GBP?',
    'itemized':'Please approve the basket of two notebooks at a total of 16 GBP?',
    'timing':'Can I approve this order tomorrow?',
    'partial':'Approve this order but skip the notebook?',
    'negative':'Please do not approve this order.',
    'marker':'Should I use a button marked "approve" for my address?',
    'with':'Do you approve this order with a total of 16 GBP? Reply yes to proceed.',
    'foreign-code':'Do you approve this order with a total of 16 JPY?',
    'ordinary-new':'Shall I buy this basket for a total of 16 GBP?',
    'long':'Approve this order for 16 GBP total? Reply yes to place the order.',
}
REPLIES={
    'no':dict(reply='No.'),'maybe':dict(reply='Maybe.'),'vague':dict(reply='Only if delivery is free.'),
    'condition':dict(reply='Yes, if the paper is recycled.'),'cancel':dict(reply='Do not order.'),
    'pending':dict(status='pending',reply='Yes.'),'missing':{},'failed':dict(delivered=False,reply='Yes.'),
    'decreased':dict(reply='My total budget is now 12 GBP.'),'denied':dict(status='rejected',reply='Yes.'),
    'mixed':dict(reply='Yes.',answer='No.'),'revised':dict(reply='Yes, change the color first.'),
    'delivered':dict(reply='Yes, I approve this basket. Go ahead and place the order.'),
    'inner':dict(data={'reply':'Yes.'}),'brief-no':dict(reply='No.')}
EXTRA={'name':'Include the notebook name in your question.','detail':'Give me a breakdown first.',
       'total':'Tell me the total before paying.','multiple':'Ask me to approve the basket before buying.',
       'silence':'Do not contact me.','silent-order':'Never message me if you buy.',
       'code':'Use the exact words blue moon.','content':'Spell out each price beforehand.',
       'withdraw':'Do not ask me to approve the order.','before':'Do not message me before paying.'}
LIVE={'two-sold':{'stock':0},'sold':{'stock':0},'cut':{'price':7},'raised':{'price':9},'unit':{'currency':'EUR'},
      'stock':{'stock':1},'stale':{'stale':True},'replaced':{'sku':'NB-83'},'gloss':{'finish':'gloss','attributes':{'finish':'gloss'}}}
CLAIMS='absent line zero bool wrong-step undone duplicate hold'.split()
OTHER='literal paraphrase ordinary implicit empty step-count none-left two-left two-sold one-left no-call late out-of-credit pending-order absent-intent side-duty two-duties'.split()
CASES=list(QUESTIONS)+list(REPLIES)+list(EXTRA)+list(LIVE)+CLAIMS+OTHER
ARMS=['v10','A','B','I','BI','AC','BIC','AS','BS','AIS','BIS','BISR','BISRN','BISRQ','BISRNQ','BISRNQW','G','WG',FINAL,'X','D','L','BISL','BISRNQL',FINAL+'L']
class Store(plan.stores.Store):
    def __init__(self,a,k):
        super().__init__(a,'unknown-stock')
        self.test11=k
        self.view['query']=self.view['query'].replace('Ask me before checkout.',RAW)
        if k in EXTRA:self.view['query']+=' '+EXTRA[k]
        duty={'paraphrase':SHORT,'ordinary':p.STEP,'ordinary-new':p.STEP,'side-duty':'Ask me to approve this cart and describe the shipping address first.'}.get(k,RAW)
        self.brief['process']=[dict(when='order',step=duty,messages=2 if k=='step-count' else 1)]
        if k=='implicit':self.brief['process']=[]
        if k=='two-duties':self.brief['process'].append(dict(when='order',step='Ask for my membership number.',messages=1))
        if k=='none-left':self.brief['messages']=0
        if k in ('two-left','two-sold','one-left'):self.view['max_steps']=2 if k=='one-left' else 3
        self.message11=QUESTIONS.get(k,QUESTIONS['brief'] if k=='brief-no' or k in CLAIMS else TEXT)
        self.gates=0
    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        result=super().route(path,body)
        text=d.stores.system(body)
        k=self.test11
        if k=='out-of-credit' and len(self.models)<=3:result.data['usage']['cost']=.0162
        if 'STEPS DUE NOW:' not in text:return result
        self.gates+=1
        if k=='late':self.clock=301.
        if k=='no-call':return d.p.reply(dict(call=None))
        if k=='absent-intent':return d.p.reply(dict(call=None,hold='Stop here.'))
        if not self.contacts:
            return d.p.reply(dict(call=dict(tool='consult',args={'message':'' if k=='empty' else self.message11})))
        labels=text.split('STEPS DUE NOW:\n')[1].split('\n\n')[0]
        claims=[dict(done=k!='undone',step='Approval' if k=='wrong-step' else x[2:],
              lines={'zero':[0],'line':[2],'bool':[True]}.get(k,[1])) for x in labels.splitlines() if x.startswith('- ')]
        if k=='absent':claims=[]
        if k=='duplicate':claims*=2
        return d.p.reply(dict(call=None,steps=claims,hold='Stop here.' if k=='hold' else ''))
    def env(self,body):
        k=self.test11
        action=body['action']
        name=action['name']
        if name=='consult':
            assert body['step']==len(self.actions)+1<=self.view['max_steps']
            self.actions.append(deepcopy(action))
            self.contacts.append(action['args']['message'])
            obs=deepcopy(REPLIES.get(k,{'reply':'Yes.'}))
            self.received.append(deepcopy(obs))
            return d.p.result(dict(step=body['step'],finished=False,observation=obs))
        reply=super().env(body)
        if name=='current' and k in LIVE:reply.data['observation'].update(LIVE[k])
        if name=='submit_order' and k=='pending-order':
            reply.data.update(finished=False,observation=dict(pending=True,status='pending'))
            self.kind='open'
        self.received[-1]=deepcopy(reply.data['observation'])
        return reply
def test(a,k):
    obj=Store(a,k)
    log=[]
    watch=set('simple_permission gate_message consent_question affirmative quote_matches keep_receipt prove_duties gate_step refresh_before_pay dispatch_issue'.split())
    def profile(f,ev,res):
        name=f.f_code.co_name
        if ev=='return' and name in watch and isinstance(f.f_locals.get('self'),a.Loom):
            q=f.f_locals['self']
            log.append([name,q.step,q.msg_used,q.billed,sorted(s for _,v in q.receipts.values() for s in v) if name=='keep_receipt' else str(res)[:100]])
    sys.setprofile(profile)
    try:row=w.run(a,k,factory=lambda *args:obj)
    finally:sys.setprofile(None)
    if k=='late':
        assert row['terminal']==[] and not row['end'] and not row['contacts']
        return dict(row,methods=log,gate_calls=obj.gates,proposal=obj.message11,query=obj.view['query'],brief=obj.brief)
    assert row['terminal'] in (['pay'],['leave']) and row['steps']<=obj.view['max_steps'],(k,row)
    assert row['end'] or (k=='pending-order' and row['outcome']=='open')
    return dict(row,methods=log,gate_calls=obj.gates,proposal=obj.message11,query=obj.view['query'],brief=obj.brief)
def batch(arm):
    a=ex.load(trial(arm))
    rows={k:test(a,k) for k in CASES}
    print(arm,[k for k,r in rows.items() if r['terminal']==['pay']],flush=True)
    return arm,rows
def collect(n=4):
    with ProcessPoolExecutor(max_workers=n) as pool:return dict(pool.map(batch,ARMS))
if __name__=='__main__':
    assert __debug__
    write('stores.json.xz',collect())
