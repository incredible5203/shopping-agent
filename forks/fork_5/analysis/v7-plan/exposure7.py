"""Observation-only v5 exposure and first missed advisory on the fresh v6 controls."""
from pathlib import Path
import sys,csv
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common7 import o,p,h,d,m
import trial7 as t, panel7 as f

def past():
    rows=[]
    for _,c,old in p.trials():
        at=last=fresh=wrong=seen=viable=delivered=0
        opened=set()
        writes=reads=0
        shop=h.Shop(c)
        for shop,i,act,obs in p.replay(c,old):
            opened.update(row['id'] for row in p.details(act,obs))
            if shop.asked and not delivered:delivered=i
            if act['name']=='trolley_contents':
                reads+=1
                fresh=i
            if act['name']!='put_quantity' or 'qty' not in obs:continue
            last=i
            at=at or i
            writes+=1
            if wrong or act['args']['verb_type']!='plus':continue
            sku=obs['id']
            row=shop.by_id[sku]
            line=next((l for l in c['lines'] if l['category']==row['aisle_name']),None)
            if not line or h.matches(row,line):continue
            wrong=i
            seen=int(sku in opened)
            viable=int(any(h.matches(shop.by_id[k],line) for k in opened))
        assert shop.verdict()==old['result']['verdict']
        rows.append(dict(task=c['task'],wording=c['wording'],mode=c['mode'],outcome=shop.verdict(),writes=writes,
            reads=reads,first_write=at,last_write=last,last_read=fresh,unverified=int(last>fresh),
            conflict=wrong,read_conflict=seen,read_alternative=viable,answered=delivered,
            evidence=int(seen and viable and (c['hidden'] is None or 0<delivered<wrong)),
            exhausted=int(shop.messages==3),actions=len(old['actions']),cart=len(shop.cart)))
    groups={}
    for name in sorted({r['outcome'] for r in rows}):
        rr=[r for r in rows if r['outcome']==name]
        groups[name]=dict(n=len(rr),**{k:sum(bool(r[k]) for r in rr) for k in
            ('writes','reads','unverified','conflict','read_conflict','read_alternative','evidence','answered','exhausted')})
    return rows,groups

def remaining(rows):
    a=d.load(t.trial(t.FINAL))
    lines=t.trial(t.FINAL).splitlines()
    by_id={c['task']:c for c in p.panel.schedule()}
    result=[]
    for row in rows:
        if row['result']!='false_decline' or row['driver']!='follow':continue
        c=by_id[row['task']]
        ids=row['original'].split()
        right=list(m.proposed(c))[0][1]
        bad=next(i for i,j in enumerate(ids) if j!=right[i])
        seen={}
        def trace(frame,event,arg):
            if frame.f_code.co_name!='reconsider_edit' or event!='return':return
            loc=frame.f_locals
            if ids[bad] not in loc['args'].values():return
            line=frame.f_lineno
            options=loc.get('options',[])
            tie=len(options)>1 and options[0][0]==options[1][0]
            seen.update(at=line,reason='equal minimum' if tie else 'no detail group',options=len(options))
            q=loc['self']
            owner,fields=q.field_rows.get(ids[bad],(None,{}))
            prop=c['lines'][bad]['criterion']['field']
            seen.update(named=int(prop in fields),facts=int(bool(a._fact_block(q.rows[ids[bad]]))),
                        alias=int(q.field_rows.get(right[bad],(None,{}))[0]==owner),
                        matched=int(prop in q.field_rows.get(right[bad],(None,{}))[1]))
        stop=sys.getprofile()
        try:
            sys.setprofile(trace)
            r=f.run(a,c,ids,'conflict')
        finally:sys.setprofile(stop)
        assert r['wire']==row['wire'] and r['result']=='false_decline' and seen
        assert seen['reason']=='equal minimum' or not seen['facts'] and not seen['named'] and not seen['options']
        result.append(dict(task=c['task'],mode=c['mode'],proposed=ids[bad],eligible=right[bad],**seen))
    return result

if __name__=='__main__':
    assert __debug__
    rows,summary=past()
    (o.HERE/'exposure.csv').write_text(p.csv_text(rows))
    (o.HERE/'exposure.json').write_text(o.encode(summary))
    with (o.HERE/'part-GWHJR.csv').open() as stream:rest=remaining(list(csv.DictReader(stream)))
    (o.HERE/'remaining.csv').write_text(p.csv_text(rest))
    print(summary,Counter((r['at'],r['named'],r['facts'],r['options']) for r in rest))
