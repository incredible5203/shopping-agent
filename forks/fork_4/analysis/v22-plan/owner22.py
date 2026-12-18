"""Does one extracted field discharge a two-item choice duty? Isolate pre-cart state."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panels22 import ARM,e,v
api=e.api

def episode(a,policy,case,stage,room):
    prompt='Ask which glaze I require for the '+('mug' if case=='named' else 'item')+'.'
    step=dict(step=prompt,when='choose',reply=True,messages=1)
    approval=dict(step=api['check'].DUTY,when='order',messages=1,reply=True)
    answers=['For mugs, I require glaze exactly "Ivory".']
    if case=='owner':answers=['For plates, I require glaze exactly "Ivory".']
    if case=='stale':answers+=['Actually, I need a different glaze.']
    if case=='negated':answers=['No, that is not my choice.']
    q,w=api['seed'](a,answers,steps=10,messages=room,duties=[step,approval])
    q.items[0].shelf='mugs'
    q.items.append(a.Item('plate','plates',1,[]))
    q.cart_lines={}
    q.brief['ask_first']=['glaze']
    q.request=q.view['query']='Buy one from category "mugs". Ask me which "glaze" I require.'
    if case=='shared':q.request+=' Buy one from category "plates". Ask me which "glaze" I require.'
    q.gate_stage=stage
    raw=q.send([(1,'glaze','Which glaze should the mug have?')],1)
    assert len(raw)==1
    if case=='earlier':q.items[0].told.append('glaze: Ivory')
    heard={} if case in ('unread','earlier') else dict(needs=[dict(item=2 if case=='owner' else 1,need='glaze: '+('Navy' if case=='misread' else 'Ivory'))])
    with patch.object(q,'hear',return_value=heard):
        q.finish_ask(1,['glaze'],['glaze'],raw,[])
    if case=='stale':q.send([(1,'glaze','Anything else?')],1)
    q.gate_stage=''
    before=q.choice_ready() and not q.gate_due('choose')
    terms=q.field_terms()
    matches=[(n,t) for n,i in enumerate(q.items,1) if (t:=terms.get(i.shelf)) and t[0]=='glaze' and t[2]]
    grounded=(len(matches)==1 and matches[0][0]==1 and matches[0][1][1]=='ivory' and (1,a._spelled('glaze')) in q.field_done
              and any(v.casefold()=='glaze: ivory' and v not in q.items[0].dropped for v in q.items[0].told))
    if policy=='blind' and q.field_done or policy=='bound' and grounded:
        q.proven.add(('choose',prompt,''))
    if policy=='citation':
        q.verify_lines('choose',dict(steps=[dict(done=True,step=prompt,lines=[1])]))
    after=q.choice_ready() and not q.gate_due('choose')
    old=len(w.wire)
    edit=q.act('set_quantity',dict(sku=api['ITEM'],qty=1))
    return dict(raw=before,after=after,grounded=grounded,told=list(q.items[0].told),done=sorted(q.field_done),
                owner=q.choice_fields(step),msgs=q.msg_used,free=q.msgs_free(),reserved=q.reserved(),consent=bool(q.consent),
                edited=edit is not None,wire=w.wire,extra=len(w.wire)-old,requests=w.model,reason=q.block_reason)

def run():
    report={}
    for code,policy in [('base','unchanged'),(ARM,'unchanged'),(ARM,'blind'),(ARM,'citation'),(ARM,'bound')]:
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        rows={}
        totals=Counter()
        for case in ('exact','named','shared','owner','unread','misread','earlier','negated','stale'):
            for stage in ('','choose'):
                for room in ((3,4) if case=='stale' else (2,3)):
                    key=f'{case}/{stage or "interview"}/{room}'
                    r=rows[key]=episode(a,policy,case,stage,room)
                    ok=case in ('exact','named')
                    totals.update(n=1,ready=r['after'],new=r['after'] and not r['raw'],false_clearance=r['after'] and not ok,
                        safe_clearance=r['after'] and ok,edited=r['edited'],wrong_edit=r['edited'] and not ok,
                        calls=r['requests'],consent=r['consent'])
        report[code if policy=='unchanged' else policy]=dict(sha256=a.source_digest,totals=totals,rows=rows)
    assert report['base']['rows']==report[ARM]['rows']
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,default=sorted))
