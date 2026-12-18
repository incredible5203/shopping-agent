"""Independent omitted fields, partial openings, corrected buyers and late actions."""
from collections import Counter
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panels22 import ARM,e,v,new
api=e.api
KINDS=('exact','suffix','absent','withheld','null','blank','optional','other','two_sources','read_fit',
       'read_mismatch','late','late_read','hidden','hidden_fit','many','after','ambiguous')
class World(e.Market):
    def __init__(self,a,case,limit):
        hidden=case.startswith('hidden')
        super().__init__(a,'reply_fit' if hidden else 'read_fit',limit)
        self.kind22=case
        self.opening=not case.startswith('read_') and case!='late_read'
        self.inspected=False
        self.query='Order one from category "mugs"'+('. Ask me which "inlay" I want.' if hidden else ' with "inlay" exactly "Jade".')
        if case=='optional':self.query+=' This is optional.'
        if case=='other':self.query=self.query.replace('"mugs"','"bowls"')
        self.query+=f' You may send {self.messages} messages.'
        self.index=0
        row=dict(sku=api['ITEM'],title='Mug',category='mugs',price=9,stock=2)
        facts={'rim':'wide','origin':'local'}
        if case not in ('absent','withheld'):
            facts['inlay']=' JADE ' if case in ('exact','hidden_fit','read_mismatch') else 'Jade green'
        if case=='null':facts['inlay']=None
        if case=='blank':facts['inlay']=''
        if case=='two_sources':row['inlay']='jade'
        self.rows=[dict(row,attributes=facts)]
        if case in ('late','many','after','late_read'):
            self.rows.append(dict(row,sku=new.ALT,price=11,attributes=dict(inlay='jade')))
        if case=='ambiguous':
            self.rows.append(dict(row,attributes=dict(inlay='jade')))
        self.record=dict(row,properties=dict(inlay='Jade' if case=='read_fit' else 'Blue',origin='local'))
    def infer(self,body):
        got=super().infer(body)
        if self.requests[-1]=='brief':
            data=json.loads(got['content'])
            data['items']=data['items'][:1]
            got['content']=json.dumps(data)
        if self.requests[-1]=='loop' and (self.opening or self.inspected):
            self.index+=1
            if self.index==1:
                name,args='set_quantity',dict(sku=new.ALT if self.kind22=='many' else api['ITEM'],qty=1)
            elif self.kind22 in ('late','late_read') and self.index in (3,4):
                name,args='set_quantity',dict(sku=api['ITEM'],qty=0) if self.index==3 else dict(sku=new.ALT,qty=1)
            else:name,args='checkout',{}
            got['tool_calls'][0]['function']=dict(name=name,arguments=json.dumps(args))
        return got
    def respond(self,path,body):
        act=body.get('action') or {}
        if act.get('name')=='set_quantity' and act['args']['qty']==0:
            assert body['step']==len(self.wire)+1
            self.cart.pop(act['args']['sku'],None)
            self.wire.append([act['name'],act['args']])
            return api['response'](dict(step=body['step'],finished=False,observation=dict(ok=True,cart=[])))
        if act.get('name')=='inspect' and act['args']==dict(sku=new.ALT):
            assert body['step']==len(self.wire)+1 and self.rows[-1]['sku']==new.ALT
            self.wire.append([act['name'],act['args']])
            return api['response'](dict(step=body['step'],finished=False,replayed=False,observation=self.rows[-1]))
        obj=super().respond(path,body)
        if act.get('name')=='ask':
            self.answers[-1]='For mugs, I want inlay exactly "Jade".'
            obj.data['observation']=dict(reply=self.answers[-1])
        return obj

def run():
    report={}
    for code in ('base','O','OM','I','IM','OT','OMT','OK','K',ARM):
        a=api['load'](v.write(code))
        rows={}
        totals=Counter()
        if code=='base':base=rows
        with patch.object(e,'Market',World):
            for case in KINDS:
                for n in (6,15):
                    k=f'{case}/{n}'
                    r=rows[k]=e.record(a,case,n)
                    cart={}
                    for op,args in r['wire']:
                        if op=='set_quantity':
                            if args['qty']:cart[args['sku']]=args['qty']
                            else:cart.pop(args['sku'],None)
                    correct=case in ('exact','withheld','optional','read_fit') or (case=='hidden_fit' and bool(r['answers'])) or cart=={new.ALT:1}
                    graded=case not in ('ambiguous','other','two_sources')
                    r.update(cart=cart,graded=graded,valid=graded and r['bought'] and correct,wrong=graded and r['bought'] and not correct)
                    b=base[k]
                    totals.update(n=1,graded=graded,valid=r['valid'],wrong=r['wrong'],done=r['finished'],new_open=b['finished'] and not r['finished'],
                        added=r['wrong'] and not b['wrong'],lost=b['valid'] and not r['valid'],gained=not b['valid'] and r['valid'],
                        blocked=b['wrong'] and not r['wrong'],extra=max(0,r['requests']-b['requests']),saved=max(0,b['requests']-r['requests']),
                        ungraded=not graded and r['wire']!=b['wire'],calls=r['requests'])
        report[code]=dict(sha256=a.source_digest,totals=totals,rows=rows)
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
