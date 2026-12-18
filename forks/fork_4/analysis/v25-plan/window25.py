"""Find the first feasible public-evidence window on each recorded v20 store path."""
from collections import Counter
import inspect,json,runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy25 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v22-plan'))
import evidence22 as e

def observer():
    src=inspect.getsource(e.record)
    src=v.swap(src,"            return s.evaluate(c,'order',cart,True,True,False)","""            grade=s.evaluate(c,'order',cart,True,True,False)
            if policy=='require' and all(covered) and set(q.named_terms)==required and grade=='correct_order' and not shop.finish:
                edits=sum(cart.get(k,0)!=shop.cart.get(k,0) for k in set(cart)|set(shop.cart))
                ask=bool(c['approval'] and (edits or not shop.consent))
                steps=55-i
                assert c['hidden'] is None or shop.asked
                win=dict(i=i,edits=edits,ask=ask,left=steps,messages=3-shop.messages,
                         space=steps>=edits+int(ask)+1,room=shop.messages+int(ask)<=3)
                seen.setdefault('proved',win)
                if win['space'] and win['room']:seen.setdefault('feasible',win)
            return grade""")
    # Read exactly after each response. This removes the old first-edit snapshot.
    src=v.swap(src,"    first=None","    seen={}")
    src=v.swap(src,"        if name=='put_quantity' and first is None:first=state()","        if name=='put_quantity':seen.setdefault('edit',i)")
    src=v.swap(src,"    last=state()","""        if name=='contact_customer' and shop.messages==3:seen.setdefault('spent',i)
        last=state()
    return dict(**seen,last=last,group=group,approval=c['approval'],lines=len(categories))""")
    src=src[:src.index('    assert {cat for cat,t')]
    env=dict(vars(e))
    exec(compile(src,'window.py','exec'),env)
    return env['record']

def run():
    record=observer()
    old=v.c.read(v.HERE.parent/'v22-plan/out/evidence22.json')['tasks']
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    agents=[load(v.write(k)) for k in ('base',ARM)]
    tasks={}
    groups={}
    for c,r,a,peers in e.panel():
        task=c['task']
        g=old[task]['group']
        row,trial=[record(agent,c,r,a,g) for agent in agents]
        assert row==trial and row.pop('last')==old[task]['last']
        tasks[task]=row
        w=row.get('proved',{})
        ok='feasible' in row
        groups.setdefault(g,Counter()).update(n=1,approval=row['approval'],multi=row['lines']>1,proved=bool(w),
            feasible=ok,early=ok and row['feasible']['i']<row.get('edit',56),
            no_slot=bool(w) and not w['room'],short=bool(w) and not w['space'],
            spent_before_edit=row.get('spent',99)<row.get('edit',56),
            approval_before_edit=row['approval'] and row.get('spent',99)<row.get('edit',56),
            spent_after_window=ok and row['feasible']['ask'] and row['feasible']['i']<row.get('spent',-1)<row.get('edit',56))
    assert len(tasks)==540
    return dict(base=agents[0].source_digest,trial=agents[1].source_digest,groups=groups,tasks=tasks)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
