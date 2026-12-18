"""Audit changed price predicates and retain the independent populations separately."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core13 import *
from variants13 import variant, FINAL

def older():
    studies=read('regression.json.xz')
    prior,current=(studies[k]['tail']['changed_predicates'] for k in ('v12',FINAL))
    changed={k for k in set(prior)|set(current) if prior.get(k)!=current.get(k)}
    assert len(changed)==3
    x=plan.projection.preserve7.x
    data={}
    for _,c,t in x.p.trials():
        k=c['task']
        if k not in changed:continue
        row={}
        for arm in ('v12',FINAL):
            a=ex.load(variant(arm))
            checks=[]
            def trace(frame,event,result):
                if event=='return' and frame.f_code.co_filename=='<plan>' and frame.f_code.co_name=='quote_matches':
                    v=frame.f_locals
                    checks.append(dict(question=v['question'],codes=sorted(v.get('codes',[])),unit=v['unit'],matched=result))
            p=sys.getprofile()
            try:
                sys.setprofile(trace)
                basket,flags=x.matrix.project(a,c,t)
            finally:sys.setprofile(p)
            row[arm]=dict(checks=checks,basket=basket,flags=flags)
        assert row['v12']['basket']==row[FINAL]['basket']
        data[k]=row
    assert len(data)==3
    return data

def past():
    rows=list(csv.DictReader((base.HERE/'events.csv').read_text().splitlines()))
    contacts=list(csv.DictReader((base.HERE/'contacts.csv').open()))
    payments=read('../v10-paid/results.json')
    assert len(rows)==len(set(r['task'] for r in rows))==540 and len(contacts)==1555
    assert payments['overall']['v10']['passed']==279
    assert {q['task'] for q in rows if q['group']=='granted'}==set(read('projection.json'))
    by={}
    for g in sorted(set(r['group'] for r in rows)):
        block=[r for r in rows if r['group']==g]
        by[g]=dict(n=len(block),remaining_at_most_two=sum(int(r['left'])<=2 for r in block),
                   **{k:sum(int(r[k])>0 for r in block) for k in (
                   'first_fit','lost_fit','changed_after_fit','excluded_adds_read','repeated_searches','read_current')})
    old=read('../v9/panel.json')
    unresolved=list(csv.DictReader((HERE.parent/'v10-plan/remaining.csv').open()))
    remaining=Counter(r['group']+'/'+r['selected'] for r in unresolved if r['group']!='terms')
    assert remaining=={'lost/false_decline':163,'price/false_decline':81,'price/not_cheapest':61}
    return dict(paid_v10=by,common_reply=Counter(r['answer'] for r in contacts).most_common(1)[0][1],
                stress={k:v['verdicts'] for k,v in old['summary'].items()},stress_misses=remaining)

def run():
    return normalize(dict(older=older(),evidence=past()))
if __name__=='__main__':
    assert __debug__
    write('residual.json',run())
