"""Causal probes for stale cancellations in a local seller fixture only. Never change numbered code."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import runpy,sys,json,re
A=Path(__file__).resolve().parent
B=runpy.run_path(str(A/'followup-Codex.py'))
H,D,pack,sha=[B[k]for k in ('H','D','pack','sha')]
arms=('base95','phrases','reset','approval','amount','literal','both')
def cases():
    out=B['fresh'](('studio',))
    m,cs=H['get']('studio')
    for k,c in cs.items():
        if c['initial']==c['target'] or c['script']!='arrival-approval':continue
        go='You may pay now.'
        restart=['Cancel my order.','You may prepare the cart only.','When will it arrive?']
        for tag,answers,goal in [
            ('neutral-grant',[go],'buy'),('neutral-wait',['Please wait.'],'prepare'),
            ('neutral-question',['When would my order arrive?'],'prepare'),
            ('neutral-cancel',['Cancel my order.'],'preserve'),
            ('quote-label',['My next reply is text for the tag.',go],'prepare'),
            ('seller-grant',[dict(reply=go,sender='seller')],'prepare'),
            ('lost-grant',[dict(reply=go,delivered=False)],'prepare'),
            ('later-fee',[go],'prepare')]:
            t=B['changed'](c,tag,restart+answers,goal)
            if tag=='later-fee':
                t['fee']=9
                t['limit']+=2
            out['studio/'+tag+'/'+k.split('/',1)[1]]=m,t
    return out
def execute(arm):
    path=q/('base95.py'if arm=='base95'else'phrases.py')
    if forward:path=q/('base96.py'if arm=='base95'else'forward.py')
    pair=H['load'](str(path))
    cls=pair[0].Loom
    original=cls.note_reply
    log=[]
    def measured(ep,reply,sent,number,text):
        if not ep.msg_used:ep.initial_probe_limit=getattr(ep,'pay_term',None)
        quoted=bool(ep.shopper_words and re.search(r'\b(next|following) (reply|answer|message)\b.{0,75}\b(text|print|engrave|label|tag|card|sign)\b',ep.shopper_words[-1],re.I))
        r=original(ep,reply,sent,number,text)
        if ep.cancelled_order and not getattr(ep,'cart_pause',False) and getattr(ep,'resumed_at',-1)>0:
            direct=not ep.reply_failed and pair[0]._obs(reply) in ('You may pay now.',{'reply':'You may pay now.'})
            if arm in ('literal','both') and quoted:return r
            if arm=='reset' or direct:
                if arm in ('amount','both'):
                    cap=ep.initial_probe_limit
                    if not cap:return r
                    ep.pay_term=min(cap,getattr(ep,'pay_term',None)or cap,key=lambda x:(x[0],not x[1]))
                ep.cancelled_order=''
                log.append(ep.msg_used)
        return r
    rows={}
    interventions={}
    if arm not in ('base95','phrases'):cls.note_reply=measured
    try:
        for k,(m,c) in sorted(deck.items()):
            log=[]
            rows[k]=H['visit'](m,pair,c)
            if log:interventions[k]=log
    finally:cls.note_reply=original
    print(arm,len(rows),len(interventions),flush=True)
    return arm,rows,interventions
if __name__=='__main__':
    q=Path(sys.argv[1])
    write='--generate'in sys.argv
    forward='--forward'in sys.argv
    assert not(forward and write)
    programs=B['materialize'](q,('base95','phrases'))
    deck=cases()
    cs={k:c for k,(m,c)in deck.items()}
    if write:
        with get_context('fork').Pool(4)as workers:result=workers.map(execute,arms)
        control=result[0][1]
        rows={a:{k:r for k,r in v.items()if a=='base95'or r!=control[k]}for a,v,_ in result}
        record=dict(rows=rows,changes={a:h for a,v,h in result if h})
    else:
        record=D['unpack'](A/'refusal-Codex.json.xz')
        rows=record['rows']
    if forward:
        info=H['read'](A/'transfer-Codex.json')['programs']
        for arm in ('base96','forward'):assert B['T']['meta']((q/(arm+'.py')).read_text())==info[arm]
        with get_context('fork').Pool(4)as workers:result=workers.map(execute,arms)
        for arm,actual,history in result:
            assert actual==rows['base95']|rows[arm],arm
            assert history==record['changes'].get(arm,{}),arm
        print('Matched all v96 follow-up outcomes and intervention turns',len(deck)*len(arms))
    prior=D['unpack'](A/'adverse-Codex.json.xz')
    for a in ('base95','phrases'):
        for k,r in prior[a].items():
            if k.startswith('studio/'):assert rows[a][k]==r
    stats=H['assess'](cs,rows)
    doc=dict(programs=programs,inputs=sha(pack(cs)),results=stats)
    H['store']('refusal',doc,record,write)
    for a,r in stats['all'].items():print(a,*(r[k]for k in ('n','correct','gains','lost','new','charges','edit','valid','extra','local','contacts','unfinished')))
