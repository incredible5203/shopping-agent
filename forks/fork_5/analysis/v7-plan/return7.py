"""Fresh buyer exercising a prior successful edit pattern, with a second chance to correct."""
from pathlib import Path
import sys,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common7 import o,p,h,d,m,prior
import trial7 as t

def run(a,c,items,driver):
    q=p.setup(a,c)
    shop=h.Shop(c)
    d.p.Proxy.target=lambda path,body:d.p.result(shop.respond(body))
    good,bad=items
    for ident in (good,bad):
        q.absorb(q.act('detail_product',{'chosen_item_id':ident})['observation'])
    ask=re.search(r'Ask me which "([^"]+)"',q.request)
    q.send([(1,'','Which '+ask[1]+' do you require?')],floor=1)
    def call(role,args):
        name=q.roles[role]
        job=a._Pending(name,args,{})
        job.mark=q.call_mark(name,args)
        return q.carry_out(job)
    changes=[]
    suggestions=[]
    for op,ident in [('plus',good),('discard',good),('plus',bad),('discard',bad),('plus',good)]:
        if op=='discard' and ident not in shop.cart:continue
        before=q.step
        note=call('cart',dict(verb_type=op,article=ident,count_needed=q.items[0].qty))
        if q.step==before:
            assert op=='plus' and ident==bad and note.endswith('Inspect "'+good+'"')
            suggestions.append(note)
            if driver=='skip':continue
            note=call('cart',dict(verb_type=op,article=ident,count_needed=q.items[0].qty))
        assert q.step==before+1 and dict(shop.cart)==q.cart_lines,(op,ident,note)
        changes.append(dict(op=op,cart=dict(shop.cart),dropped=sorted(q.dropped)))
    call('cart_view',{})
    assert q.gate('order')[0]
    q.act(q.roles['buy'],{})
    assert shop.verdict()=='correct_order' and q.finished and shop.messages==1 and q.billed==0
    return dict(task=c['task'],suggestions=suggestions,edits=changes,steps=q.step,messages=shop.messages,paid=q.billed,
                result=shop.verdict(),actions=[k for k,_ in shop.history],wire=prior.digest(shop.history))

def study():
    past=o.read('exposure.json')
    assert past['correct_order']['conflict']==1
    _,c,old=next(tr for tr in p.trials() if tr[1]['task']=='t-a8ce20f147')
    pair=[act['args']['article'] for act in old['actions'] if act['name']=='put_quantity' and act['args']['verb_type']=='plus'][:2]
    choices={'historical':pair,'minimum':[ids[0] for _,ids in m.proposed(c)]}
    result={}
    for arm in ('','H','J','W',t.FINAL):
        a=d.load(t.trial(arm))
        r={name+'/'+driver:run(a,c,items,driver) for name,items in choices.items() for driver in ('skip','repeat')}
        result[arm or 'v6']=r
        for k,row in r.items():
            ref=result['v6'][k]
            assert row['result']==ref['result'] and row['steps']<=ref['steps']
            if k.endswith('/repeat'):assert row['wire']==ref['wire']
    return result

if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
