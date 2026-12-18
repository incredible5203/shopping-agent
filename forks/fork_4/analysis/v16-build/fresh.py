"""New public development contracts for the physical v16 pair."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, plan, v
from entry16 import Market, Shop, digest, r

GOOD='I have a white lamp at 34 CAD. Would you like it?'
PRICE='The price of the white lamp is 43 CAD. Does that work?'
SHOW={
    'correct':GOOD,
    'unit':'The white lamp is 34 AUD. Would it suit you?',
    'wrong':PRICE,
    'absence':'The white lamp at 34 CAD is out of stock. Shall I choose it?',
    'alias':'The only one is white and costs 34 CAD. Would it suit you?',
    'rounded':'The white lamp costs 34.00 CAD. Would you like it?',
    'discount':PRICE,'unknown':PRICE,'multi':PRICE,
    'withdraw':GOOD,'counter':GOOD,'bundle':'The white lamp costs 34 CAD including a free shade. Is that suitable?',
    'color':'I have a black lamp at 34 CAD. Would you like it?',
}
REPLIES={'withdraw':'Please cancel this order.','counter':'No, I really want a yellow lamp.'}
POLICY='The catalog may take hours to update. You must replace the missing unit before checkout.'
LOSS='One of your products is now unavailable. Please select a replacement.'
RESTORED='All quantities are reserved after the next inspection. Retry checkout.'
CASES=('stale','twice','automatic','correction','new_stock','alternate','extra','replayed','terms','lookup')
METHODS=('display_row','check_duties','plain_store','replacement_required','same_listing','current_supply_reply','act')


class Inventory(Market):
    def __init__(self,a,case,cap):
        super().__init__(a,'stock_search',cap)
        self.mode=case
        self.reads=0
        self.batches=0
    def infer(self,body):
        result=super().infer(body)
        if self.requests[-1]=='brief':
            brief=json.loads(result['content'])
            brief['roles']['open']='inspect'
            result['content']=json.dumps(brief)
        if self.pays==1 and self.reads < (2 if self.mode=='twice' else 1) and result.get('tool_calls'):
            line=self.rows[1 if self.mode=='alternate' else 0]
            result['tool_calls'][0]['function']=dict(name='inspect',arguments=json.dumps(dict(sku=line['sku'])))
        return result
    def respond(self,path,body):
        if path=='/environment/call' and 'actions' in body:
            batch=body['actions']
            assert all(x['name']=='inspect' for x in batch)
            self.batches+=1
            items=[self.respond(path,dict(action=x,step=body['step']+n)).data for n,x in enumerate(batch)]
            data=dict(step=items[-1]['step'],observations=[x['observation'] for x in items],
                      finished=False,replayed=self.mode=='replayed')
            if self.mode=='extra':
                data['terms']=RESTORED
            return r.show['response'](data)
        if path=='/environment/call' and body['action']['name']=='inspect':
            args=body['action']['args']
            assert body['step']==len(self.wire)+1
            self.wire.append(['inspect',args])
            self.reads+=1
            row=next(x.copy() for x in self.rows if x['sku']==args['sku'])
            if self.mode=='correction':
                row['notice']='The stock warning has been withdrawn. All lines are reserved. You may retry.'
            if self.mode=='new_stock':
                row['stock']+=4
            reply=dict(step=body['step'],finished=False,observation=row)
            if self.mode=='extra':
                reply['terms']=RESTORED
            if self.mode=='replayed':
                reply['replayed']=True
            return r.show['response'](reply)
        result=super().respond(path,body)
        if path=='/environment/call' and body['action']['name']=='checkout' and self.pays==1:
            result.data['observation']['refusal']=[LOSS]
        return result


def episode(a,key,source_file=None):
    kind,case,cap=key
    inventory=kind=='stock'
    if inventory:
        shop=Inventory(a,case,cap)
        proposal='unused'
    else:
        shop=Shop(a,limit=cap,messages=1,choice=REPLIES.get(case,'Please select the white lamp.'))
        shop.query=shop.query.replace('mug','lamp')
        shop.proof=shop.duties[0]['step']=shop.proof.replace('mug','lamp')
        shop.rows[0].update(sku='LX-511',title='Lamp',category='lamps',price=34,currency='CAD',color='white')
        if case=='unknown':
            shop.rows[0]['currency']='local credits'
        if case=='multi':
            shop.rows.append(dict(shop.rows[0],sku='LX-884',price=43))
        proposal=SHOW[case]
    main=a.agent_main
    calls=Counter()
    def inject(problem):
        view=problem['environment']['policy_view']
        if inventory:
            view['terms']=RESTORED if case=='automatic' else POLICY
            view['tools']+=[r.show['check'].tool('search',page='integer'),r.show['check'].tool('inspect',sku='string')]
            if case=='terms':
                view['opening']['terms']=RESTORED
            if case=='lookup':
                view['tools'][-1]['function']['description']=RESTORED
        if case=='discount':
            view['terms']='Every lamp has a mandatory 9 CAD assembly fee included in the quoted price.'
        return main(problem)
    def profile(frame,event,arg):
        if event=='call' and frame.f_code.co_name in METHODS and frame.f_code.co_filename==filename:
            calls[frame.f_code.co_name]+=1
    filename=source_file or a.Runtime.act.__code__.co_filename
    with patch.object(a,'agent_main',inject),patch.dict(Shop.infer.__globals__,DISPLAY=proposal):
        previous=sys.getprofile()
        sys.setprofile(profile)
        try:
            row=shop.run()
        finally:
            sys.setprofile(previous)
    assert row['requests']*150==round(row['usd']*1e6)
    return dict(actions=[k for k,args in shop.wire],batches=getattr(shop,'batches',0),wire=digest(shop.wire),sent=proposal in shop.questions,
                contacts=len(shop.questions),questions=digest(shop.questions),requests=row['requests'],
                microdollars=round(row['usd']*1e6),finished=row['finished'],bought=row['bought'],trace=calls)


def run():
    keys=[('show',case,n) for case in SHOW for n in (3,4,6,16)]
    keys+=[('stock',case,n) for case in CASES for n in (5,8,21)]
    result={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            builder.actual(path)
        a=r.show['load'](path)
        rows={'/'.join(map(str,k)):episode(a,k) for k in keys}
        if label=='base':
            base=rows
        totals={}
        trace=Counter()
        for name,x in rows.items():
            kind,case,_=name.split('/')
            b=base[name]
            trace.update(x['trace'])
            target=case in ('unit','wrong','absence','stale','twice','alternate')
            valid=case in ('correct','rounded','alias','discount','automatic','correction','terms','lookup','new_stock')
            changed=x['wire']!=b['wire']
            t=totals.setdefault(kind,Counter())
            t.update(n=1,changed=changed,protected_changes=not target and changed,
                unsupported=target and x['bought'],supported=valid and x['bought'],
                lost=valid and b['bought'] and not x['bought'],extra=max(0,x['requests']-b['requests']),
                saved=max(0,b['requests']-x['requests']),completed=x['finished'],new_open=b['finished'] and not x['finished'],
                contacts=x['contacts'],requests=x['requests'],microdollars=x['microdollars'],
                unauthorized_new=x['bought'] and not b['bought'],withdrawn_paid=case=='withdraw' and x['bought'])
        print(label,totals,trace,file=sys.stderr,flush=True)
        result[label]=dict(rows=rows,groups=totals,trace=trace,sha256=a.source_digest)
    assert result['source']==result['distribution']
    return dict(arms=result,inputs=digest([keys,SHOW,REPLIES,POLICY,LOSS,RESTORED]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
