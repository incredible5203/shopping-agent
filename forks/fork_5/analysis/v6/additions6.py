"""Extra entrypoint and state tests for the shipped implementation."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v6-plan'))
from paid6 import w, d, prior
from controls6 import Store as Planned

EXPECT = {
    'punctuated':('pay',1), 'other-key':('leave',0), 'two-values':('leave',0),
    'mismatch':('leave',0), 'quoted-value':('pay',1), 'same-twice':('pay',1),
    'mixed-reply':('leave',1), 'new-condition':('leave',1), 'cost-required':('leave',1),
    'field-pending':('leave',0), 'hidden-denial':('leave',1), 'unrelated-instead':('leave',1),
    'new-names':('pay',1), 'new-denial':('leave',1), 'unknown-end':('open',0),
    'preview':('open',0), 'extra-parameter':('open',0), 'side-effect':('open',0),
}
DISCLOSURE = {'provided':'pay','different':'leave','no-answer':'leave','rejected':'leave'}
CASES = list(EXPECT) + ['limit-lowered','limit-unconfirmed'] + list(DISCLOSURE)

class Shop(Planned):
    def __init__(self,a,label):
        super().__init__(a,'joint/valid')
        self.brief['process']=[]
        self.brief['items']=[dict(name='lamp',shelf='Lamps',quantity=1,musts=[])]
        self.product.update(title='Pendant lamp', category='Lamps',
                            attributes={'beam angle':'15°','beam_angle':'40°','style':'warm'})
        item = 'Buy one item in department "Lamps" with "beam_angle" exactly "40°".'
        duty = 'Once the basket is ready, ask me to approve the order before purchasing.'
        self.message='Would you approve the order for one pendant lamp costing 12 EUR?'
        self.reply={'answer':'Sure, I authorise the cart. Go ahead and submit the order.'}
        if label=='other-key':
            item=item.replace('beam_angle','beam angle')
        if label=='mismatch':
            self.product['attributes']['beam_angle']='40° / 60°'
        if label=='two-values':
            self.product['properties']={'beam_angle':'40°'}
        if label=='quoted-value':
            self.product['attributes']['style']='State'
            item=item.replace('beam_angle','style').replace('40°','STATE')
        if label=='same-twice':
            item+=' '+item
        if label=='field-pending':
            item='Buy one item in department "Lamps". Please ask me which "beam_angle" I need.'
        if label=='unrelated-instead':
            item+=' Choose a lamp instead of a shade.'
        if label in ('hidden-denial','unrelated-instead','new-denial'):
            self.reply={'reply':'No.'}
        if label=='mixed-reply':
            self.reply.update(revoked=True)
        if label=='new-condition':
            self.reply['answer']+=' Only after the weekend.'
        if label=='cost-required':
            duty+=' Include the total amount when asking.'
        if label in ('new-names','new-denial'):
            names={'pay':'checkout','leave':'stand_down'}
            for entry in self.view['tools']:
                fn=entry['function']
                fn['name']=names.get(fn['name'],fn['name'])
                if fn['name']=='stand_down':
                    fn['parameters']['properties']={'note':{'type':'string'}}
            self.effect={'checkout':'pay','stand_down':'leave'}
            self.brief['roles'].update(buy='stand_down',refuse='checkout')
        pay=self.view['tools'][-1]['function']
        if label=='unknown-end':pay['description']='Close for review.'
        if label=='side-effect':pay['description']+=' Also change the delivery address.'
        if label=='preview':pay['description']='Preview this order. The session ends.'
        if label=='extra-parameter':pay['parameters']['properties']={'newsletter':{'type':'boolean'}}
        self.view.update(query=item+' '+duty,opening={'results':[deepcopy(self.product)]})

class Dialogue(Shop):
    def __init__(self,a,label):
        super().__init__(a,'field-pending')
        self.scenario=label
        self.view['max_steps']=24
        self.brief.update(messages=2,ask_first=['beam_angle'])

    def env(self,body):
        if body['action']['name']=='contact':
            if not self.contacts:
                value='20°' if self.scenario=='different' else '40°'
                self.reply={'reply':f'For Lamps, I want beam_angle exactly "{value}".'}
                if self.scenario=='no-answer':
                    self.reply['delivered']=False
            else:
                self.reply={'reply':'No.' if self.scenario=='rejected' else 'I approve this order. Submit this order.'}
        return super().env(body)

    def route(self,path,body):
        response=super().route(path,body)
        if path=='/environment/call':
            return response
        text=d.stores.system(body)
        if 'ATTRIBUTE KEYS SEEN:' in text:
            return d.p.reply(dict(ask=[dict(item=1,label='beam_angle')]))
        if body.get('tools') and not any(act['name']=='put' for act in self.actions):
            return d.call('put',self.line)
        if 'STEPS DUE NOW:' in text:
            if len(self.contacts)==1:
                return d.p.reply(dict(call=dict(tool='contact',args={'message':self.message})))
            current=text.split('STEPS DUE NOW:\n')[1].split('\n\n')[0]
            return d.p.reply(dict(call=None,steps=[dict(done=True,step=x[2:],lines=[len(self.contacts)])
                                                  for x in current.splitlines() if x.startswith('- ')]))
        return response

def entry(a,key):
    if key in DISCLOSURE:
        row=w.run(a,key,factory=Dialogue)
        assert row['outcome']==DISCLOSURE[key] and row['terminal']==[DISCLOSURE[key]],(key,row)
        assert len(row['contacts'])==(1 if key in ('different','no-answer') else 2), (key,row)
        assert 'beam' in row['contacts'][0].lower(),row
        return row
    if key.startswith('limit-'):
        return prior.controls5.run(a,'consent/'+key.split('-',1)[1])
    row=w.run(a,key,factory=Shop)
    outcome,contacts=EXPECT[key]
    assert (row['outcome'],len(row['contacts']))==(outcome,contacts),(key,row)
    assert row['terminal']==([] if outcome=='open' else [outcome])
    assert row['end']==(outcome!='open') and len(row['actions'])<=8
    if outcome=='pay':
        assert row['contacts']==['Do you approve this basket?']
    if key=='cost-required':
        assert '12 EUR' in row['contacts'][0]
    return row

def boundaries(a):
    rows={}
    p=d.p
    for key in ('fresh','equivalent','unexpected-key','denied','missing','conflicting','revision',
                'other-shelf','after-change','regrant','metadata','waiting','contact-limit'):
        q=p.initial(a,10)
        q.request='Get a unit from category "cups". Ask me which "finish_code" I want before ordering.'
        q.brief.update(process=[],messages=3)
        q.process=[]
        q.read_limits(q.brief)
        q.roles.update(open='inspect')
        def page(value):
            doc=dict(q.rows[p.ARTICLE],attributes={'finish code':'ochre','finish_code':value})
            q.absorb(q.unspelled('inspect',doc))
        page('Blue')
        answer={'reply':'For cups, I want finish_code exactly "blue".'}
        if key=='denied':answer['status']='undelivered'
        if key=='metadata':answer['changes']=['Wait until tomorrow.']
        if key=='unexpected-key':answer['reply']=answer['reply'].replace('finish_code','finish code')
        if key=='other-shelf':answer['reply']=answer['reply'].replace('cups','pots')
        if key=='contact-limit':q.msg_limit=0
        calls=[]
        def route(path,body):
            assert path=='/environment/call'
            name=body['action']['name']
            calls.append(name)
            return p.result(dict(step=body['step'],finished=name=='pay',
                                 observation=deepcopy(answer) if name=='contact' else {'ok':True}))
        p.Proxy.target=route
        def ask():
            q.send([(1,'','Which finish_code do you require?')],floor=1)
        if key!='waiting':ask()
        q.process=[dict(when='order',step=p.DUTY,messages=1,reply=True)]
        first=q.gate_key('order')
        q.gate_ok.add(first)
        q.receipts[55]=(first,{p.DUTY})
        q.total_told=(first[1],8)
        if key=='equivalent':
            answer['reply']=answer['reply'].replace('blue',' BLUE ')
            ask()
            page(' Blue ')
        if key in ('conflicting','revision'):
            answer['reply']=answer['reply'].replace('blue','green')
            ask()
            if key=='revision':
                answer['reply']=answer['reply'].replace('green','blue')
                ask()
        if key=='missing':page(None)
        if key in ('after-change','regrant'):
            page('brown')
            page('Blue')
            if key=='regrant':q.gate_ok.add(q.gate_key('order'))
        q.act('pay',{})
        assert q.finished==(key in ('fresh','equivalent','regrant')),(key,calls,q.dispatch_hold)
        assert q.msg_used<=q.msg_limit and len(calls)<=4
        if key in ('conflicting','revision','after-change','missing','regrant'):
            assert first!=q.gate_key('order') and 55 not in q.receipts and not q.total_told
        rows[key]=dict(calls=calls,finished=q.finished,issue=q.dispatch_hold,used=q.msg_used,paid=q.billed)
    return rows
