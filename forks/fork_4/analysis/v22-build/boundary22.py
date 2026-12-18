"""Independent causal comparisons for a new currency and interrupted authorization."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh22 import b, api, x


def currency(a):
    rows={}
    for unit in ('CZK','NOK'):
        receipt=dict(ok=False,status='Total changed! New total: 6.72 '+unit+'.')
        with patch.dict(x.REPLIES,unit=('block',receipt)):
            for shape in ('old_ask','late_flag','first5','first8'):
                for n in (4,10):
                    name=f'{unit}/{shape}/{n}'
                    r=x.episode(a,('unit',shape,n,''))
                    assert r['complete']
                    rows[name]=dict(wire=r['wire'],calls=r['calls'],repeat=r['repeat'],stale=r['seen'][0]['stale'])
    for k,r in rows.items():
        assert r['wire'][:3]==rows[k.replace('CZK','NOK')]['wire'][:3]
    return rows


def lifecycle(a):
    rows={}
    class Interrupted(Exception):
        pass
    for stage in ('before_edit','after_edit','before_reply','after_reply','at_buy','no_delivery','interrupted','stale','late_denial'):
        for cap in (4,11):
            shop=api['Shop'](a,kind='none',messages=1,approval=True,limit=cap)
            proposed='Shall I place the basket as it stands now?'
            original=shop.respond
            act,send,guard=a.Runtime.act,a.Heron.send,a.Heron.check_duties
            visits=[]
            event=[]
            cleanup=[]
            def respond(path,body):
                response=original(path,body)
                if (body.get('action') or {}).get('name')=='ask':
                    result=dict(reply='Yes!')
                    if stage=='no_delivery':result=dict(error='delivery interrupted')
                    if stage=='late_denial':result=dict(reply='Please cancel this order.')
                    response.data.update(observation=result,replayed=stage=='stale')
                    shop.answers[-1]=next(iter(result.values()))
                return response
            def contact(q,questions,*args,**kwargs):
                if stage=='interrupted' and q.gate_stage=='order':
                    visits.append(q)
                    event.append('interrupted')
                    raise Interrupted
                return send(q,questions,*args,**kwargs)
            def duty(q,*args,**kwargs):
                try:
                    return guard(q,*args,**kwargs)
                except Interrupted:
                    # Inspect the exception boundary before the harness ends this probe.
                    cleanup.append(not hasattr(q,'confirming_key'))
                    q.cancelled=True
                    return False,''
            def observe(q,name,args):
                visits.append(q)
                if not event and ((stage=='before_edit' and name==q.cart_tool)
                        or (stage=='before_reply' and name==q.ask_tool)
                        or (stage=='at_buy' and name==q.buy_tool)):
                    event.append(stage)
                    q.cancelled=True
                r=act(q,name,args)
                if not event and ((stage=='after_edit' and name==q.cart_tool)
                        or (stage=='after_reply' and name==q.ask_tool)):
                    event.append(stage)
                    q.cancelled=True
                return r
            shop.respond=respond
            with patch.dict(shop.infer.__globals__,PERMIT=proposed),patch.object(a.Heron,'send',contact), \
                    patch.object(a.Heron,'check_duties',duty),patch.object(a.Runtime,'act',observe):
                r=shop.run()
            assert visits and all(not hasattr(q,'confirming_key') for q in visits)
            if stage=='interrupted':assert cleanup and all(cleanup)
            rows[f'{stage}/{cap}']=dict(wire=shop.wire,calls=r['requests'],done=r['finished'],bought=r['bought'],
                event=event,clean=cleanup,contacts=len(shop.questions))
    return rows


def run(op):
    report={}
    for label,path in dict(base=b.CONTROL,**b.FILES).items():
        if label!='base':b.actual(path)
        a=(x.d.f.load if op=='currency' else api['load'])(path)
        rows=globals()[op](a)
        if label=='base':base=rows
        totals=Counter()
        for k,r in rows.items():
            ref=base[k]
            if op=='currency':
                totals.update({k.split('/')[0]:int(r['repeat'])})
            else:
                totals.update(done=r['done'],purchased=r['bought'],opened=ref['done'] and not r['done'],
                    extra_contact=max(0,r['contacts']-ref['contacts']))
            totals.update(n=1,calls=r['calls'],extra=max(0,r['calls']-ref['calls']))
        report[label]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    assert report['source']==report['distribution']
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
