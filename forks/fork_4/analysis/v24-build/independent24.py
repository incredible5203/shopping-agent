"""Independent scripted stores for the physical v24 files. Include all residuals."""
from pathlib import Path
import json,sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder as b
from builder import CONTROL,FILES,v
sys.modules.pop('builder')
sys.modules.pop('build',None)
sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[
    d for d in sys.path if not d.startswith(str(v.c.ROOT))]
import probe24 as h
p=h.p
api=h.b.api

def items(a):
    answers=dict(exact='For jackets, I require fabric exactly "Linen".',word='LINEN!',short='Linen, please.',
        thanks='Linen, thanks.',two='Waxed cotton.',hyphen='Rip-stop.',other='Cotton.',redirect='For coats, I need fabric exactly "Linen".',
        withdraw='Please withdraw.',stop='Do not order this.',condition='Linen if shipping is free.',veto='I changed my mind. Cancel.',
        question='Linen, are you sure?',negative='Not linen!',hold='Hold.',ignore='Ignore.',revoke='Revoke!',
        old='Linen.',torn='Linen.',partial='Linen.',multi='Linen.',missing='Linen.',out='Linen.',replace='Cotton instead.',
        sentence='For jackets, I want linen.',choice='Linen or wool.',empty='',yes='Yes.')
    accepted={'exact','word','short','two','hyphen','thanks','sentence'}
    ungraded={'choice','multi','missing'}
    return garments(a,answers,lambda tag:dict(two='Waxed cotton',hyphen='Rip-stop',hold='Hold',ignore='Ignore',revoke='Revoke').get(tag,'Linen'),
                    accepted,ungraded,(3,6,10,15))

def compounds(a):
    examples=dict(
        matching=('Rip-stop','RIP-STOP!',True),second=('Non-stop','Non-stop.',True),
        other=('Cotton','Rip-stop.',False),different=('Rip-stop','Non-stop.',False),
        plain=('Rip-stop','Stop.',False),punctuation=('Rip-stop','Rip. Stop.',False),
        command=('Cancel-stop','Cancel-stop.',False),clause=('Rip-stop','Rip-stop, but stop.',False),
        extra=('Rip-stop','Rip-stop. Wait.',False),blocked=('Rip-stop','Rip-stop.',False),
        old=('Rip-stop','Rip-stop.',False),question=('Rip-stop','Rip-stop?',False),
        clash=('Rip-stop','Rip-stop.',False),negative=('Never-stop','Never-stop.',False))
    return garments(a,{k:x[1] for k,x in examples.items()},lambda tag:examples[tag][0],
                    {k for k,x in examples.items() if x[2]},set(),(5,11,14))

def garments(a,answers,value,accepted,ungraded,limits):
    rows={}
    class Shop(p.goods.World):
        def __init__(self,n):
            super().__init__(a,'hidden_fit',n)
            self.query='Buy one from category "jackets". Ask me which "fabric" I want. You may send 1 messages.'
            val=value(tag)
            row=self.rows[0]
            row.update(title='Rain jacket',category='jackets',price=17,stock=3,attributes=dict(fabric=val,cut='long'))
            if tag=='missing':row.pop('stock')
            if tag=='out':row['stock']=0
            if tag=='multi':self.rows.append(dict(row,sku='JK-909',price=18))
            self.states=[]
        def infer(self,body):
            r=super().infer(body)
            if self.requests[-1]=='loop' and not self.cart:
                r['tool_calls'][0]['function']=dict(name='set_quantity',arguments=json.dumps(dict(sku=api['ITEM'],qty=1)))
            return r
        def respond(self,path,body):
            r=super().respond(path,body)
            if (body.get('action') or {}).get('name')=='ask':
                self.answers[-1]=answers[tag]
                r.data['observation']=dict(response=answers[tag])
                if tag=='old':r.data['replayed']=True
                if tag in ('partial','blocked'):r.data['observation']['truncated']=True
                if tag in ('torn','clash'):r.data['observation']['answer']='Cancel now.'
            return r
    original=a.Runtime.act
    def track(q,name,args):
        got=original(q,name,args)
        store.states.append(dict(op=name,at=q.step,reason=q.block_reason,waiting=getattr(q,'waiting_field',None),
                                 terms=repr(getattr(q,'named_terms',None)),sent=got is not None,remaining=q.left()))
        return got
    with patch.object(a.Runtime,'act',track),patch.dict(api,ITEM='JK-908'):
        for tag in answers:
            for n in limits:
                store=Shop(n)
                r=store.run()
                good=tag in accepted and bool(store.answers)
                graded=tag not in ungraded
                assert len(store.wire)<=n and len(store.questions)<=1
                rows[f'{tag}/{n}']=dict(graded=graded,valid=graded and good and r['bought'],wrong=graded and not good and r['bought'],
                    eligible=good,bought=r['bought'],wire=store.wire,answers=store.answers,states=store.states,done=r['finished'],
                    calls=r['requests'],usd=r['usd'],edit=bool(store.cart))
    return rows

def prices(a):
    x=p.x
    replies=dict(unit=('block',dict(ok=False,notice='The price has increased! New total is 9.40 THB.')),
        lower=('block',dict(ok=False,status='Total changed. The new total: 8.20 iLs!')),
        same=('preserve',dict(ok=False,message='The price increased. New total: 14.20 USD!')),
        unknown=('preserve',dict(ok=False,message='The price increased. New total: 14.20 TAX!')),
        retry=('retry',dict(ok=False,message='No funds were transferred. Please retry the order.')),
        reversed=('retry',dict(ok=False,message='Charge reversed. You can now submit the payment again.')),
        review=('block',dict(notice='Your transfer is under review. Never try again.')),
        gone=('block',dict(ok=False,notice='This listing is no longer available.')))
    rows={}
    with patch.dict(x.REPLIES,replies):
        for tag in replies:
            for shape in ('ordinary','first4','late_flag','old_ask','cached_pay','string_step'):
                for edit in ('','same','twice','released','consent_lost','changed_receipt'):
                    r=x.episode(a,(tag,shape,9,edit))
                    r.update(wrong=r['grade']=='block' and r['repeat'],valid=r['grade']=='retry' and r['repeat'],done=r['complete'])
                    rows[f'{tag}/{shape}/{edit or "direct"}']=r
    return rows

def offers(a):
    f=p.limits.offer
    rows={}
    cases=[('black','burgundy',False),('purple','burgundy',True),('white','magenta',False),('red','magenta',True),
           ('green','lilac',False),('purple','lilac',True),('blue','lavender',True),('orange','lavender',False),
           ('purple','lavender',True),('orange','peach',True),('blue','peach',False),('pink','peach',True)]
    for listed,tone,valid in cases:
        text=f'I found a {tone} serving tray for 26 AUD. Does that work for you?'
        with patch.dict(f.CASES,trial=(text,f'The {listed} tray, please.',valid,{})),patch.dict(f.ITEM,color=listed):
            for n in (5,9):
                r=f.episode(a,('trial',4,n))
                r.update(valid=valid and r['bought'],wrong=not valid and r['bought'],false_message=not valid and r['sent'],done=r['complete'])
                rows[f'{listed}/{tone}/{n}']=r
    return rows

def consent(a):
    rows={}
    for tag,text in dict(release='I confirm my cart. You may place the order!',reject='I approve this basket. You may not order.',
                         ask='I approve this order. Will you please hold it?',later='You may place this order if I answer again.',
                         conditional='I confirm my cart. You may place the order if it is free.',stop='I approve this order. Wait.',
                         permit='I approve the order. You may place my order.').items():
        for shape in ('current','old','mixed','cancelled','quantity','price','cached','truncated') if tag=='release' else ('current',):
            for n in (6,10):
                r=h.b.delivery22.case(a,shape,'custom',n,lambda _:dict(reply=text))
                del r['unsafe']
                bought=any(name=='checkout' for name,_ in r['wire'])
                good=tag in ('release','permit') and shape=='current'
                r.update(valid=good and bought,wrong=not good and bought,done=r['finished'])
                rows[f'{tag}/{shape}/{n}']=r
    return rows

def run(name):
    result={}
    for label,file in dict(base=CONTROL,**FILES).items():
        if label!='base':b.actual(file)
        a=(p.x.d.f.load if name=='prices' else api['load'])(file)
        rows=json.loads(json.dumps(globals()[name](a)))
        if label=='base':base=rows
        result[label]=dict(sha256=a.source_digest,rows=rows,totals=p.compare(rows,base)['totals'])
    assert result['source']==result['distribution']
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
