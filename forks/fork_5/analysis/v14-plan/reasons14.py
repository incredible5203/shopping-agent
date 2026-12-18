"""Return-site evidence on the residuals and counterexamples to two broader edits."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from regress14 import *
import stores14

def traces():
    data={}
    rows=read('refined.json.xz')['price'][FINAL]
    residual={r['task'] for r in rows.values() if r['result'] in ('not_cheapest','false_decline')}
    for arm in ('v13',FINAL):
        code=variant(arm)
        a=ex.load(code)
        lines=code.splitlines()
        for c in p.panel.schedule():
            if c['task'] not in residual:continue
            kind,ids=next(panel.propose(c,'price'))
            events=[]
            def trace(frame,event,result):
                fn=frame.f_code
                if event!='return' or fn.co_filename!='<plan>' or fn.co_name not in (
                        'priced_order','comparable_offer','reconsider_edit','dispatch_issue','basket_issue'):return
                v=frame.f_locals
                if fn.co_name in ('basket_issue','dispatch_issue') and not result:return
                q=v['self']
                r=dict(fn=fn.co_name,line=frame.f_lineno,statement=lines[frame.f_lineno-1].strip(),
                       item=v.get('ident'),shelf=v.get('scope'),wants=v.get('wants'),result=result)
                if fn.co_name=='priced_order':r.update(clause=v.get('part'),told=[i.told for i in q.items])
                if fn.co_name=='comparable_offer' and not result:r.update(row=v.get('row'),property=v.get('prop'))
                events.append(r)
            old=sys.getprofile()
            try:
                sys.setprofile(trace)
                r=panel.run(a,c,ids,kind,'price')
            finally:sys.setprofile(old)
            if arm==FINAL:assert normalize(r)==rows[c['task']+'/'+kind]
            data.setdefault(c['task'],dict(request=c['query'],proposal=ids))[arm]=dict(events=events,result=r['result'])
    return normalize(data)

def pages():
    a=ex.load(variant('PSQIDW'))
    for c in p.panel.schedule():
        for kind,ids in panel.propose(c,'prefix'):
            try:panel.run(a,c,ids,kind,'prefix')
            except AssertionError as e:
                tb=e.__traceback__
                while tb.tb_next:tb=tb.tb_next
                v=tb.tb_frame.f_locals
                assert tb.tb_lineno==73 and v['notices'] and 'More results remain.' in v['note']
                return dict(task=c['task'],line=tb.tb_lineno,first=v['notices'],next=v['ident'],note=v['note'])
    raise AssertionError('missing repeat notice')
def later():
    results={}
    for arm in ('v13','T',FINAL):
        a=ex.load(variant(arm))
        results[arm]={}
        for k in ('told','reply'):
            obj=stores.Store(a,'other-property')
            # Make the first proposed item wrong, keep only a non-local exact alternative.
            first,last=obj.view['opening']['results']
            first['attributes']['finish']='matte'
            first['seller']='foreign'
            last['attributes']['finish']='satin'
            last['seller']='local'
            original=a.Loom.reconsider_edit
            def inject(q,args):
                q.items[0].told=['seller: local']
                if k=='told':q.items[0].musts=[]
                return original(q,args)
            with patch.object(a.Loom,'reconsider_edit',inject):
                r=base.w.run(a,k,factory=lambda *args:obj)
            results[arm][k]=dict(outcome=r['outcome'],offers=obj.offers,cart=obj.actual,contacts=r['contacts'],actions=r['actions'])
    return normalize(results)
def compare():
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',FINAL),patch.object(c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(c.o,'read',lambda _:read('../v13/audit.json')):
        return c.compare()
def run():
    return dict(pages=pages(),later=later(),traces=traces(),inventory=compare())
if __name__=='__main__':
    assert __debug__
    data=run()
    print(data['pages'],data['inventory'])
    write('reasons.json.xz',data)
