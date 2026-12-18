"""Additional entrypoint cases against the staged or frozen implementation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v3-plan'))
import decision3 as d

def variants(a):
    for name,question,expected in (
        ('currency-suffix','Would you approve the order at 12 eur?', 'pay'),
        ('currency-prefix','Please confirm this purchase for eUr 12.', 'pay'),
        ('other-prefix','Please confirm this purchase for uSd 12.', 'leave'),
        ('other-suffix','Do you approve the order at 12 usd?', 'leave'),
        ('two-codes','Do you approve the order at eur $12?', 'leave'),
        ('two-totals','The total is 17 eur. Do you approve the order at 12 EUR?', 'leave'),
        ('wrong-units','Can you confirm the order of 3 jar at 12 EUR?', 'leave'),
        ('future','Should I place the order at 12 EUR after delivery?', 'leave'),
        ('unrelated','May I confirm the order number?', 'leave'),
        ('right-item','Can you approve this jar for 12 eur?', 'pay'),
    ):
        w=d.World(a,'ask/ordinary')
        w.message=question
        yield name,w,expected,1
    for name,receipt,expected in (
        ('wrapped',{'payload':{'response':{'answer':'Yes.'}},'id':'17'},'pay'),
        ('rival',{'reply':'Yes.', 'body':{'shopper_reply':'Do not order.'}},'leave'),
        ('failed',{'reply':'Yes.', 'delivery':{'failed':True}},'leave'),
        ('canceled',{'response':{'answer':'Yes.'},'delivery':{'canceled':True}},'leave'),
        ('pending',{'reply':'Yes.', 'details':{'status':'processing'}},'leave'),
        ('change',{'reply':'Yes.', 'body':{'new_requirements':['Use another seller.']}},'leave'),
        ('conditional',{'answer':'Yes, provided that I get a discount.'},'leave'),
        ('cancellation',{'shopper_reply':'Do not buy this.'},'leave'),
    ):
        w=d.World(a,'ask/ordinary')
        w.reply=receipt
        yield name,w,expected,1
    for name,values,expected in (
        ('checkout',['no_purchase','checkout'],'pay'),
        ('abstain',['abstain','place_order'],'pay'),
        ('clip',['decline','purchase'],'open'),
        ('mapping',['decline','purchase'],'open'),
        ('rival-schema',['decline','purchase'],'open'),
        ('double-buy',['order','purchase'],'open'),
    ):
        w=d.World(a,'role/reversed-enum')
        fn=w.view['tools'][-1]['function']
        prop=fn['parameters']['properties']['mode']
        w.positive=values[1]
        prop['enum']=values
        w.brief.update(buy_args={'mode':values[0]},refuse_args={'mode':values[1]})
        if name=='clip':
            prop['maxLength']=5
        if name=='mapping':
            fn['description']='Reversed. Purchase means refuse and decline means buy.'
            w.positive='decline'
        if name=='rival-schema':
            prop['oneOf']=[{'const':'purchase'}]
        yield name,w,expected,0
    for name,request,result,expected,count in (
        ('notify','Please notify me that you are declining.',{'sent':True},'leave',1),
        ('reason','Include the reason. Tell me you are declining.',{'sent':True},'open',0),
        ('silent','Do not message me. Tell me you are declining.',{'sent':True},'open',0),
        ('undelivered','Tell me you are declining.',{'ok':True,'delivery':{'undelivered':True}},'open',1),
        ('rejected','Tell me you are declining.',{'ok':True,'delivery':{'accepted':False}},'open',1),
    ):
        w=d.World(a,'end/empty')
        w.view['query']='Buy one jar only if it costs at most 5 EUR. '+request
        w.reply=result
        yield name,w,expected,count

def challenge(a):
    rows={}
    for name,w,expected,count in variants(a):
        d.p.Proxy.target=w.route
        log=a.agent_main(w.question)
        assert not [r for r in log if r['kind'] in ('crash','soft_crash')], name
        last=log[-1]
        assert last['kind']=='calls' and not last['in_flight_micro']
        exposure=last['paid_micro']+last['uncertain_micro']
        assert exposure<=48855 and len(w.models)==len(last['model'])
        assert len(w.contacts)==count<=w.brief['messages'],(name,w.actions)
        assert w.kind==expected and w.outcomes==([] if expected=='open' else [expected]),(name,w.actions,w.kind)
        assert all(t['name'] for t in w.actions)
        if name in ('checkout','abstain'):
            assert w.actions[-1]['args']==dict(mode=w.positive)
        rows[name]=dict(outcome=w.kind,actions=w.actions,requests=len(w.models),exposure=exposure)
    assert len(rows)==29
    return rows

if __name__=='__main__':
    assert __debug__
    print(d.encode(challenge(d.load((d.FORK/'agent.py').read_text()))),end='')
