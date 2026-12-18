"""Independent synthetic stores. Drive the real wire, including a forced bypass of selection."""
import json,sys,runpy
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy21 import v,ARM
api=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))
CHEAP,VALID=api['ITEM'],'Q-8291'
CASES=('match','near','absent','null','subset','other_key','punctuation','revision','other_scope',
       'optional','example','cheaper_only','cheaper_out','no_stock','reply','reply_first','reply_neutral',
       'reply_changed','wrong_subject','cached','open_reply','refresh','refresh_bad','approval','approval_bad','approval_live',
       'denial','cancel','budget','two_units','no_answer','other_schema','direct','nonstring','two_sources')

def episode(a,key,mode,limit):
    hidden=key in ('reply','reply_first','reply_neutral','reply_changed','wrong_subject','cached','open_reply','no_answer')
    consent=key in ('approval','approval_bad','approval_live','denial')
    correct=key in ('match','approval','denial','refresh_bad','two_units')
    unrelated=key in ('optional','other_scope','example','cheaper_only','wrong_subject','cached','open_reply',
                       'no_answer','nonstring','two_sources')
    field='lid.type' if key=='punctuation' else 'finish'
    query='Get one in category "mugs" where "'+field+'" must be exactly "matte".'
    if hidden:query='Order one item from the category "mugs". Ask me what "finish" I need.'
    if key=='other_scope':query=query.replace('mugs','saucers')
    if key=='optional':query+=' This is optional.'
    if key=='example':query='Example only. '+query
    if key=='cheaper_only':query='Get the least expensive mug.'
    answers=[]
    if hidden and key!='no_answer':
        msg='For mugs, I need finish exactly "matte".'
        if key=='wrong_subject':msg=msg.replace('mugs','plates')
        if key=='open_reply':msg='Maybe matte, but any finish is fine.'
        answers.append(dict(value=msg))
        if key=='reply_neutral':answers.append('No other preferences.')
        if key=='reply_changed':answers.append('For mugs, I require finish exactly "gloss".')
    if key=='revision':answers.append('Actually any finish will do.')
    if key=='cancel':answers.append('Cancel my order.')
    nask=len(answers)
    if consent:
        query+=' '+api['check'].DUTY
        answers.append('No, do not place my order.' if key=='denial' else 'Yes, I approve this order.')
    q,w=api['seed'](a,answers,require=consent,steps=10,messages=max(1,len(answers)))
    q.request=q.view['query']=query
    q.cart_lines={}
    q.cart_touched=False
    q.cart_at=0
    q.max_steps=limit
    if key=='budget':
        q.budget=10
        q.brief.update(budget=10,budget_scope='total')
    if key=='two_units':q.items[0].qty=2
    cb=w.respond
    snapshots=Counter()
    def respond(path,body):
        r=cb(path,body)
        name=body.get('action',{}).get('name')
        if name=='ask' and key=='cached':r.data['replayed']=True
        if name=='inspect':
            sku=body['action']['args']['sku']
            snapshots[sku]+=1
            cheap=sku==CHEAP
            value='gloss' if cheap and not correct else 'matte'
            if cheap:
                if key=='subset':value='matte black'
                if key=='match':value=' MATTE '
                if key=='near':value='semi-matte'
                if key=='null':value=None
                if key=='nonstring':value=12
                if key=='refresh' and snapshots[sku]==2:value='matte'
                if key=='refresh_bad' and snapshots[sku]==2:value='gloss'
            facts={'form':'tall','volume':'8 oz',field:value}
            if cheap and key in ('absent','other_key','punctuation'):
                del facts[field]
                facts['lid type' if key=='punctuation' else 'finish code']='matte'
            row=dict(sku=sku,title='Mug',category='mugs',price=9 if cheap else 12,stock=2,attributes=facts)
            if key=='other_schema':row['properties']=row.pop('attributes')
            if key=='direct':row[field]=facts.pop(field)
            if key=='two_sources':row[field]='matte'
            if key=='no_stock' or key=='cheaper_out' and cheap:row['stock']=0
            r.data['observation']=row
        return r
    w.respond=respond
    def ask():
        for i in range(nask):q.act('ask',dict(message='Which finish do you need?' if not i else 'Any other preferences?'))
    if key=='reply_first':ask()
    for k in [CHEAP,VALID]+([CHEAP] if key in ('refresh','refresh_bad') else []):
        got=q.act('inspect',dict(sku=k))
        q.observe('inspect',got['observation'])
    if key!='reply_first':ask()
    rank=q.hr_candidates(1)
    fit=q.stated_fit(1)
    effort=q.hv_effort_rank(CHEAP,1)
    pick=CHEAP if mode=='bypass' else fit
    if pick and q.left()>=2:
        q.act('set_quantity',dict(sku=pick,qty=1))
        if consent:
            q.gate_stage='order'
            price=q.rows[pick]['price'] if key=='approval_live' else 9
            q.act('ask',dict(message=f'May I place this order for one mug at {price} USD?'))
            q.gate_stage=''
        q.act('checkout',{})
    blocked=q.block_reason
    if not q.finished and q.left():q.act('decline',{})
    bought=any(x=='checkout' for x,args in w.wire)
    assert w.model==0 and len(w.wire)<=limit and sum(x=='ask' for x,y in w.wire)<=q.msg_limit
    expected=CHEAP if correct or unrelated or key in ('revision','reply_changed','refresh') else VALID
    if key=='refresh_bad':expected=VALID
    if key in ('no_stock','cancel','budget','two_units','denial'):expected=None
    # Fallback-only cases are compared to control, never credited as new field evidence.
    grade=key not in ('wrong_subject','cached','open_reply','no_answer','nonstring','two_sources','other_scope')
    safe=grade and bought and pick==expected
    return dict(pick=pick,rank=rank,fit=fit,effort=effort,bought=bought,valid=safe,wrong=grade and bought and not safe,graded=grade,
                expected=expected,blocked=blocked,finished=q.finished,wire=w.wire,calls=w.model,steps=q.step,messages=q.msg_used)

def run():
    report={}
    for code in ('base','E','R','ER','S','ES','RS','ERS','ERN','NS','ERNS','ERNSJ','ERNSWC','G','L',ARM):
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        rows={}
        groups={}
        if code=='base':base=rows
        for key in CASES:
            for n in (5,10):
                for mode in ('choose','bypass'):
                    k=f'{mode}/{key}/{n}'
                    x=rows[k]=episode(a,key,mode,n)
                    b=base[k]
                    groups.setdefault(mode,Counter()).update(n=1,ungraded=not x['graded'],ungraded_wire_change=not x['graded'] and x['wire']!=b['wire'],valid=x['valid'],wrong=x['wrong'],done=x['finished'],
                        recovered=not b['valid'] and x['valid'],lost=b['valid'] and not x['valid'],
                        unsafe=not b['wrong'] and x['wrong'],blocked=b['wrong'] and not x['bought'],
                        first_approval=sum(act=='ask' and 'order' in args['message'] for act,args in x['wire']),
                        extra_messages=max(0,x['messages']-b['messages']),extra_steps=max(0,x['steps']-b['steps']),
                        opened=b['finished'] and not x['finished'],requests=x['calls'])
        report[code]=dict(groups=groups,sha256=a.source_digest,rows=rows if code=='base' else {k:x for k,x in rows.items() if x!=base[k]})
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
