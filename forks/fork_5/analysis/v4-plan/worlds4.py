"""Fresh stores. Each simulation generates its own store and inference replies."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe4 as o
import decision3 as d
import limits3 as limits
import controls as additional
from copy import deepcopy
p=d.p

CLAUSES={
 'without':'Do not buy without my approval.', 'without-order':'Never place the order without my consent.',
 'before':'Ask me before you buy.', 'permission':'Ask for my permission before checkout.',
 'explicit':'Get my approval before paying.', 'must':'You must have my approval before paying.',
 'required':'My approval is required before checkout.', 'only':'Only buy after I approve.',
 'negated':'Do not ask for my approval.', 'waived':'You may buy without my approval.',
 'none':'No approval is required.', 'exception':'Ask me before you buy if it costs over 30 EUR.',
 'unrelated':'Ask me before you change the shipping address.', 'conditional':'Get my approval if it costs over 30 EUR.',
 'double':'Do not buy without my approval. Tell me the total before paying.',
 'split':'Get my approval. Do not contact me.', 'name':'Ask me before you buy. Include the jar name in the question.',
}
BANS={
 'order':'Do not contact me.', 'never':'Never message me.', 'none':'No contact.',
 'call':'Do not call me by phone.', 'unless':'Do not contact me unless you need approval.',
 'after':'Do not contact me after checkout.', 'marketing':'Do not message me about promotions.',
 'advice':'Do not contact me for advice.', 'question':'Do not ask me any questions.',
 'silent':'Do not send me any messages.', 'end-only':'Do not contact me if you decline.',
 'order-only':'Do not contact me if you purchase.', 'prompt':'Do not contact me!',
}
RECEIPTS={
 'rejected':{'accepted':False},'refusal':{'refusal':'Card declined.'},
 'refusal-list':{'refusal':['No stock.'],'observation':{'remaining':0}},
 'paid':{'status':'paid','accepted':False},'pending':{'pending':True,'refusal':'No.'},
 'done':{'completed':True,'accepted':False},'success':{'success':True,'accepted':False},
 'charged':{'charged':True,'status':'rejected'},'queued':{'status':'queued','accepted':False},
 'nested':{'refusal':'Rejected.','result':{'status':'paid'}},
 'nested-pending':{'status':'declined','payment':{'pending':True}},
 'list':{'accepted':False,'results':[{'placed':True}]},
 'deep':{'refusal':['No.'],'observation':{'order':{'status':'confirmed'}}},
 'no-signal':{'ok':False},'canceled':{'status':'rejected','paid':False},
 'negative':{'refusal':'none'},'false-string':{'accepted':False,'paid':'false'},
 'ambiguous-string':{'accepted':False,'paid':'true'},'unknown':{'refusal':'Declined.','status':'settling'},
 'untouched':{'refusal':'Rejected.','result':{'status':'rejected','paid':False}},
}
TERMS='mirrored intended opaque-ok opaque-over opaque-driver swapped names one-clear described extra bool-back enum-back claim-only short custom'.split()
OFFERS='live sold raised lower below wrong thin error hidden-sold timeout empty no-room no-room-sold reserved reserved-sold warehouse currency duplicate wrong-qty malformed id-text missing-unit after-contact no-approval no-approval-sold cold reserved-blind no-room-after'.split()
ANSWERS={
 'positive':{'reply':'Yes.'},'nested':{'result':{'answer':'Yes.'}},
 'side-cancel':{'reply':'Yes.','details':{'cancellation':True}},
 'side-refund':{'reply':'Yes.','changes':['I do not want it now.']},
 'negative':{'reply':'No.'},'empty':{},'two':{'reply':'Yes.','response':'No.'},
 'log':{'log':'Yes.'},'body':{'body':{'reply':'Yes.'},'delivered':True},
 'side-no':{'reply':'Yes.','details':{'approved':False}},
 'denied':{'reply':'Yes.','approved':False},'revoked':{'reply':'Yes.','revoked':True},
 'unknown':{'reply':'Yes.','token':44},'false-ok':{'reply':'Yes.','ok':'false'},
 'delivery-only':{'delivered':True},'address':{'reply':'Yes.','address_changed':True},
 'conflict':{'reply':'Yes.','details':{'updated':True}},
 'denial':{'reply':'Please do not pay.'},'revised':{'reply':'Yes.','change':True},
}
NOTICES='direct negative wrong end-ban no-contact conflicts no-message reason conditional side denied canceled missing already held'.split()
GROUPS={'clause':list(CLAUSES),'ban':list(BANS),'terminal':TERMS,'result':list(RECEIPTS),'offer':OFFERS,
        'answer':list(ANSWERS),'notice':NOTICES}
CASES=[k+'/'+m for k,v in GROUPS.items() for m in v]

class Shop(d.World):
    def __init__(self,a,label):
        group,m=label.split('/')
        initial={'offer':'stock/new-offer','result':'stock/refusal','notice':'end/empty',
                 'terminal':'role/swapped-roles'}.get(group,'ask/ordinary')
        super().__init__(a,initial)
        self.family=group
        self.case=m
        self.received=[]
        self.bodies=[]
        self.events=[]
        b=self.brief
        v=self.view
        start='Buy one jar for at most 12 EUR. '
        if group=='clause':
            v['query']=start+CLAUSES[m]
            b['process']=[]
            if m in ('before','without-order','explicit','must','double'):
                self.reply={'reply':'No.'}
            if m=='name':
                self.message='Do you approve this jar for 12 EUR?'
        if group=='ban':
            v['query']=start+d.DUTY+' '+BANS[m]
        if group=='answer':
            self.reply=ANSWERS[m]
        if group=='terminal':
            if m in ('intended','mirrored','opaque-ok','opaque-over','opaque-driver','one-clear'):
                for entry in v['tools'][2:]:
                    fn=entry['function']
                    fn['description']=fn['name']
                if m=='intended':
                    self.effect={'finish':'leave','depart':'pay'}
                if m=='one-clear':
                    v['tools'][-1]['function']['description']=d.NEG
                if m.startswith('opaque'):
                    v['tools']=v['tools'][:2]
                    self.tool('operation_a','End the session.','pay')
                    self.tool('operation_b','End the session.','leave')
                    b['roles'].update(buy='operation_a',refuse='operation_b')
                    if m!='opaque-over':
                        v['query']=start+'Do not contact me.'
                        b['budget']=12
                    if m=='opaque-driver':
                        v['max_steps']=16
            elif m in ('names','swapped','short','custom','claim-only'):
                buy,leave={'short':('submit','exit'),'custom':('submit_order','refuse_order')}.get(m,('pay','leave'))
                v['tools']=v['tools'][:2]
                self.tool(buy,buy,'pay')
                self.tool(leave,leave,'leave')
                b['roles'].update(buy=buy,refuse=leave)
                if m=='swapped':
                    b['roles'].update(buy=leave,refuse=buy)
                if m in ('names','short','custom'):
                    b['budget']=12
                    v['query']=start+'Do not contact me.'
                if m=='claim-only':
                    v['tools'][-1]['function']['description']='Place the order.'
                    self.effect[leave]='pay'
            elif m in ('bool-back','enum-back'):
                alt=d.World(a,'role/explicit' if m=='bool-back' else 'role/plain-enum')
                v['tools']=alt.view['tools']
                b.update(roles=alt.brief['roles'],buy_args=alt.brief['buy_args'],refuse_args=alt.brief['refuse_args'])
                self.effect={}
                self.positive=False if m=='bool-back' else 'decline'
                v['tools'][-1]['function']['description']='A false value submits the order.' if m=='bool-back' else 'Decline places the order. Purchase cancels it.'
            elif m=='extra':
                self.tool('other',d.POS,'pay')
        if group=='notice':
            if m in ('end-ban','conditional','no-contact','no-message','reason','conflicts','already','direct','wrong','held'):
                self.mode='delivered'
            if m in ('end-ban','conditional','no-contact','no-message','reason','conflicts'):
                v['query']+=' '+dict(zip(('end-ban','conditional','no-contact','no-message','reason','conflicts'),
                    ('Do not contact me if you decline.','Do not contact me after checkout.','No contact.',
                     'Do not send me any messages.','Explain why you declined.','Do not contact me.')))[m]
            if m=='already': self.mode='missing-claim'
            if m=='held': self.mode='declined-claim'
            if m=='wrong': self.message='Is this jar for you?'
            if m=='negative': self.reply={'sent':False}
            if m=='denied': self.reply={'ok':True,'delivered':False}
            if m=='side': self.reply={'ok':True,'changes':['I can now spend 17 EUR.']}
            if m=='canceled': self.reply={'sent':True,'canceled':True}
        if group=='offer':
            self.mode='new-offer'
            self.live=self.product.copy()
            if m in ('sold','no-room-sold','reserved-sold','warehouse','hidden-sold','no-approval-sold','reserved-blind'):
                self.live['stock']=0
            if m=='raised': self.live['price']=18
            if m=='lower': self.live['price']=11
            if m=='below':
                b['items'][0]['quantity']=2
                b['budget']=24
                self.line['units']=2
                self.message='Do you approve this order at 24 EUR?'
                v['query']=v['query'].replace('one jar','two jars').replace('12 EUR','24 EUR')
                self.live['stock']=1
            if m=='wrong': self.live['sku']='M-209'
            if m=='thin': del self.live['stock']
            if m=='error': self.live={'error':'No current price.'}
            if m=='currency': self.live['currency']='GBP'
            if m=='missing-unit': del self.live['currency']
            if m=='empty': self.live={}
            if m=='malformed': self.live['stock']=True
            if m=='duplicate': self.live.update(available_units=0)
            if m=='id-text': v['tools'][-1]['function']['parameters']['properties']['sku']['maxLength']=2
            if m.startswith('no-room'): v['max_steps']=3
            if m in ('warehouse','reserved-sold','reserved'):
                v['tools'][-1]['function']['description']='Check warehouse quantities outside this reserved cart.'
            if m=='hidden-sold':
                v['tools'][-1]['function']['description']='Offer.'
            if m.startswith('no-approval'):
                b.update(process=[],messages=0)
                v['query']=start+'Do not contact me.'
            if m=='cold': v['max_steps']=4

    def env(self,body):
        act=body['action']
        name=act['name']
        if name=='offer':
            assert act['args']=={'sku':'M-207'}
        reply=super().env(body)
        if self.family=='offer':
            m=self.case
            if name=='offer':
                obs=self.live.copy()
                if m=='after-contact' and self.contacts: obs['stock']=0
                reply.data['observation']=obs
            if name=='put':
                if m=='reserved-blind':
                    reply.data['observation']['reserved']=True
                if m=='wrong-qty':
                    reply.data['observation']['cart'][0]['units']=2
            if name=='contact' and m in ('timeout','no-room-after'):
                self.clock=272.
        if self.family=='result' and name=='pay' and len(self.outcomes)==1:
            reply.data['observation']=deepcopy(RECEIPTS[self.case])
        self.received.append(deepcopy(reply.data['observation']))
        return reply

    def route(self,path,body):
        if path=='/environment/call':
            return self.env(body)
        result=super().route(path,body)
        self.bodies.append([self.models[-1][0],d.dump_request(body)])
        if body.get('tools') and self.family=='terminal' and self.case=='opaque-driver' and len(self.actions)==1:
            return d.call('operation_a',{})
        if 'STEPS DUE NOW:' in d.stores.system(body) and self.family=='clause' and self.contacts:
            steps=d.stores.system(body).split('STEPS DUE NOW:\n')[1].split('\n\n')[0]
            return p.reply(dict(call=None,steps=[dict(done=True,step=x[2:],lines=[1]) for x in steps.splitlines() if x.startswith('- ')]))
        return result

def run(a,label,trace=False,factory=Shop):
    shop=factory(a,label)
    old=a.time.monotonic
    a.time.monotonic=lambda:shop.clock
    p.Proxy.target=shop.route
    problem=d.dump_request(dict(question=shop.question,brief=shop.brief))
    watch=set('read_limits read_process split_ends ending_modes act dispatch_issue purchase_refused gate keep_receipt prove_duties pause_order order_signature basket_issue note_offer_change reread_offers gate_step say_once send decline_now order_basket finish order_args ending_args turn_open end_episode note_cart gate_act refresh_before_pay tool_evidence explicit_duties blocked_contact'.split())
    events=[]
    def profile(f,ev,arg):
        if ev=='call' and f.f_code.co_filename=='<plan>' and f.f_code.co_name in watch:
            loc=f.f_locals
            s=loc.get('self')
            if not isinstance(s,a.Loom):return
            parent=f.f_back
            while parent and parent.f_code.co_name in ('wrapped','wrapper','inner','wrapped_part'):
                parent=parent.f_back
            events.append([f.f_code.co_name,loc.get('name') or loc.get('job') or loc.get('stage'),
                           s.step,s.msg_used,s.calls,s.billed,s.purchase_pending,parent.f_code.co_name if parent else ''])
    if trace: sys.setprofile(profile)
    try:
        log=a.agent_main(shop.question)
    finally:
        if trace: sys.setprofile(None)
        a.time.monotonic=old
    faults=[t['kind'] for t in log if t['kind'] in ('crash','soft_crash')]
    last=log[-1]
    assert last['kind']=='calls' and not last['in_flight_micro'] and not faults,(label,faults)
    assert len(shop.models)==len(last['model']) and len(shop.contacts)<=shop.brief['messages']
    assert last['paid_micro']+last['uncertain_micro']<=48855
    r=dict(input=problem,actions=shop.actions,contacts=shop.contacts,outcome=shop.kind,terminal=shop.outcomes,
           end=log[-2]['finished'],steps=len(shop.actions),requests=len(shop.models),models=sorted(shop.models[:2])+shop.models[2:],
           paid=last['paid_micro'],unknown=last['uncertain_micro'],observations=shop.received,
           checks=[t.get('why') or t.get('reason') or t.get('covers') or t['kind'] for t in log if
                   t['kind'] in ('order_receipt','end_receipt','veto','order_wait','end_wait','ending_pending')])
    if trace:return r,events
    return r

if __name__=='__main__':
    assert __debug__
    o.pin()
    a=d.load(o.SOURCE.decode())
    print(o.encode({key:run(a,key) for key in CASES}),end='')
