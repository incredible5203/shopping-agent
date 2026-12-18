"""Diagnostic only. Compare the inferred category column and the fixture's known column."""
import json,sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch27 as d
from anatomy27 import v,ARM,PIN

def inspect(agent,c,actions,force):
    q,s=d.seed(agent,c)
    if force:q.category_key=lambda:'aisle_name'
    with patch.object(d,'seed',return_value=(q,s)):
        r=d.drive(agent,c,actions[:-1],tail='buy')
    cols={}
    for col in ('brand','aisle_name'):
        values=[x[col] for x in q.rows.values() if col in x]
        cols[col]=dict(known=len(values),distinct=len(set(values)))
    return dict(column=q.category_key(),columns=cols,lines=q.line_owners(list(q.cart_lines)),
                ok=r['ok'],due=r['due'],matched=r['matched'],order=r['order'],verdict=r['verdict'],
                reason=r['reason'],steps=r['steps'],messages=r['messages'])

def run():
    report={}
    for arm in ('base',ARM):
        a=d.h.load(v.write(arm))
        rows={}
        totals={}
        for c,r,actions,g in d.h.panel():
            if len(c['lines'])<2 or not r['cart']:continue
            base,forced=[inspect(a,c,actions,m) for m in (False,True)]
            k=g['v26_state']
            rows[c['task']]=dict(group=k,change=g['change'],before=base,after=forced)
            totals.setdefault(k,Counter()).update(n=1,brand=base['column']=='brand',matched=base['matched'],
                   changed=base!=forced,valid=base['verdict']=='correct_order',after_valid=forced['verdict']=='correct_order',
                   added=forced['order'] and not base['order'] and forced['verdict']!='correct_order',
                   lost=base['verdict']=='correct_order' and forced['verdict']!='correct_order')
        report[arm]=dict(sha256=a.source_digest,totals=totals,rows=rows)
    assert report['base']['rows']==report[ARM]['rows']
    return dict(base=v.PIN,**report[ARM])
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
