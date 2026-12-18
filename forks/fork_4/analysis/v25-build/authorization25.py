"""Trace the actual authority writer for quoted and clarified approval questions."""
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent25 as i
api=i.p.fresh.api
REPLIES={
    'direct':{'reply':'Yes!'},'flag':{'reply':'Yes!'},'stale':{'reply':'Yes!'},
    'extra':{'reply':'Yes!','tracking':17},'conflict':{'answer':'Yes!', 'reply':'No.'},
    'reverse':{'reply':'No.', 'answer':'Yes!'},'two':{'answer':'Yes!', 'reply':'Yes!'},
    'long':{'response':'I approve this basket. Go ahead and place the order.'},
    'wait':{'reply':'Please wait.'},'stamped':{'reply':'Yes!'},'absent':{'reply':'Yes!'},
    'short':{'value':'Yes!'},'number':{'reply':'Yes!'},'mixed':{'reply':'Yes!', 'value':'No.'},
    'stop':{'reply':'Yes!','response':'Cancel this order.'},'torn':{'reply':'Yes!', 'truncated':True}}
GOOD={'direct','flag','long','short'}
KEEP={'extra','two','absent','stamped','number'}
PROMPTS={'quoted':'May I place the order for the mug at 9 USD?', 'asked':'May I place this order?',
         'rewrite':'Shall I place the full basket as it stands now? Reply yes to approve.'}

def one(a,prompt,form,n,dual=False,slots=1):
    obs=REPLIES[form]
    trace=[]
    with patch.object(api['check'],'DUTY','Get my approval before placing the order.'):
        w=api['Shop'](a,kind='none',messages=slots,approval=True,limit=n,ending=dual,extra='')
        respond=w.respond
        act=a.Runtime.act
        def supply(path,body):
            r=respond(path,body)
            if (body.get('action') or {}).get('name')=='ask':
                w.answers[-1]=next(iter(obs.values()))
                r.data.update(observation=obs.copy(),replayed=form=='stale')
                if form=='direct':r.data.pop('replayed',None)
                if form=='stamped':r.data['step']=str(r.data['step'])
                if form=='absent':r.data.pop('step',None)
                if form=='number':r.data['replayed']=0
            return r
        def watch(q,name,args):
            if name==q.ask_tool:
                before=dict(key=bool(q.consent and q.consent==q.order_key()),stage=q.gate_stage,
                            bound=hasattr(q,'confirming_key'),question=q.order_question(args['message']))
            obj=act(q,name,args)
            if name==q.ask_tool:
                trace.append(dict(**before,after=bool(q.consent and q.consent==q.order_key()),last=q.last_message,
                      denied=bool(q.denied_key),cancelled=q.cancelled,binding=bool(getattr(q,'confirming_key',None)),
                      step=q.step,count=q.env.count,rows=len(q.step_rows),observed=obj))
            return obj
        w.respond=supply
        with patch.dict(w.infer.__globals__,PERMIT=PROMPTS[prompt]),patch.object(a.Runtime,'act',watch):
            r=w.run()
    assert len(w.questions)<=slots and len(w.wire)<=n
    return dict(wire=w.wire,trace=trace,done=r['finished'],bought=r['bought'],calls=r['requests'],
           valid=form in GOOD and r['bought'],wrong=form not in KEEP|GOOD and r['bought'],graded=form not in KEEP)

def observe(a):
    rows={}
    for prompt in PROMPTS:
        for form in REPLIES:
            for n in (4,9):
                rows[f'{prompt}/{form}/{n}']=one(a,prompt,form,n)
    return rows

def run():
    data={}
    for label,file in dict(base=i.CONTROL,**i.FILES).items():
        if label!='base':i.b.actual(file)
        a=api['load'](file)
        rows=json.loads(json.dumps(observe(a)))
        if label=='base':base=rows
        assert rows==base
        data[label]=dict(rows=rows,sha256=a.source_digest,totals=i.p.compare(rows,base)['totals'])
    return data

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
