"""Independent reply, issuer and offer variants on a previously unused product."""
from pathlib import Path
import sys,json
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate24 as v
import probe24 as h
p=h.p
api=h.b.api

def reply(a):
    rows={}
    answers=dict(exact='For caps, I need lining exactly "Fleece".',brief='Fleece.',polite='Fleece please.',
        prefix='For caps, I want fleece.',locative='For caps, I want the fleece lining.',
        unrelated='For coats, I require lining exactly "Fleece".',denial='No fleece.',doubt='Fleece?',
        alternative='Fleece or linen.',revoke='Fleece. Cancel the purchase.',condition='Fleece if it is free.',
        earlier='Fleece please.',both='Fleece.',blocked='Fleece.',error='Fleece.',negative='Not fleece.',
        pause='Pause.',wait='Wait.',abort='Abort.',hold='Hold.',cancel='Cancel.',stop='Stop.',
        skip='Skip.',deny='Decline.',retract='Withdraw.',delay='Postpone.',usual='No other preferences.')
    commands='pause wait abort hold cancel stop skip deny retract delay'.split()
    good={'exact','brief','polite','prefix','locative'}
    class Caps(p.goods.World):
        def __init__(self,n):
            super().__init__(a,'hidden_fit',n)
            self.query='Order one from category "caps". Ask me which "lining" I require. You may send 1 messages.'
            value=answers[tag].strip('.') if tag in commands else 'Fleece'
            self.rows[0].update(title='Travel cap',category='caps',price=12,stock=4,attributes=dict(lining=value,band='stretch'))
        def infer(self,body):
            r=super().infer(body)
            if self.requests[-1]=='loop' and not self.cart:
                r['tool_calls'][0]['function']=dict(name='set_quantity',arguments=json.dumps(dict(sku=api['ITEM'],qty=1)))
            return r
        def respond(self,path,body):
            r=super().respond(path,body)
            if (body.get('action') or {}).get('name')=='ask':
                self.answers[-1]=answers[tag]
                r.data['observation']=dict(answer=answers[tag])
                if tag=='earlier':r.data['replayed']=True
                if tag=='both':r.data['observation']['reply']='Do not buy.'
                if tag=='blocked':r.data['observation']['truncated']=True
                if tag=='error':r.data['observation']['error']='not delivered'
            return r
    with patch.dict(api,ITEM='CAP-881'):
        for tag in answers:
            for n in (4,8,12):
                shop=Caps(n)
                r=shop.run()
                ok=tag in good and bool(shop.answers)
                graded=tag not in ('alternative','usual')
                assert len(shop.questions)<=1 and len(shop.wire)<=n
                rows[f'{tag}/{n}']=dict(graded=graded,valid=ok and r['bought'],wrong=graded and not ok and r['bought'],
                    wire=shop.wire,answers=shop.answers,done=r['finished'],edit=bool(shop.cart),calls=r['requests'],usd=r['usd'])
    return rows

def run(name,arms):
    result={}
    for code in ('base',*arms):
        path=v.write(code)
        a=(p.x.d.f.load if name=='price' else api['load'])(path)
        rows=json.loads(json.dumps(globals()[name](a)))
        if code=='base':base=rows
        result[code]=dict(**v.c.info(path.read_text()),**p.compare(rows,base))
        if code=='base':result[code]['rows']=rows
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
