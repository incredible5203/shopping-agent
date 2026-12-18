"""Enter the real hearing path with fixed reader outputs and isolate later-only edit advice."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from boundaries15 import *
def hear(a,key,reply,phrase):
    row=product('NB-52','green','finish')
    q=setup(a,[row])
    q.items[0].musts=[]
    q.field_terms.clear()
    q.field_questions.clear()
    q.lanes={1:['finish','size']}
    said=[]
    def answer(name,text,*args,**kwargs):
        said.append(name)
        if name=='hear':return dict(needs=[dict(item=1,need='finish: '+phrase)])
        if name=='sense':return dict(checks=[])
        return {}
    told=[]
    batch=[(1,'What finish or size would you like?',reply)]
    with patch.object(q,'ask',answer):
        q.hear_answer(1,['finish','size'],False,batch,told)
    assert 'hear' in said and not any(e.get('kind') in ('crash','soft_crash') for e in q.trace)
    return dict(response=reply,parsed=phrase,requests=said,active=q.needs_now(),listed=told,
                states=q.states_needs('NB-52',1),search=q.value_words(1),kind=q.reply_kind)
def seller(a,state):
    obj=stores.Store(a,'other-property')
    first,last=obj.view['opening']['results']
    first['attributes']['finish']='matte'
    first['seller']='foreign'
    last['attributes']['finish']='satin'
    last['seller']='local'
    original=a.Loom.reconsider_edit
    def inject(q,args):
        q.items[0].told=['seller: local']
        if state=='later-only':q.items[0].musts=[]
        return original(q,args)
    with patch.object(a.Loom,'reconsider_edit',inject):
        r=base.w.run(a,state,factory=lambda *args:obj)
    return dict(outcome=r['outcome'],offers=obj.offers,cart=obj.actual,contacts=r['contacts'],actions=r['actions'])
def run():
    data={}
    for arm in ('v14','B','BI',FINAL):
        a=ex.load(variant(arm))
        rows={k:hear(a,k,t,v) for k,t,v in (
            ('shade','I need olive green.','olive green'),('mix','Green or black, please.','green or black'),
            ('avoid','Avoid green.','avoid green'),('deny','No green.','no green'),('unchanged','Green please.','green please'),
            ('exact','Green.','green'),('reader-omitted','No green.','green'),('fine','Fine green.','fine green'))}
        data[arm]=dict(hearing=rows,seller={k:seller(a,k) for k in ('later-only','initial')})
        print(arm,[(k,r['active'],r['states']) for k,r in rows.items()],flush=True)
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    write('contacts.json.xz',run())
