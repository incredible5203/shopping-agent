"""Measure whether a product-specific hold makes the receipt parser safe to relax."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J.parent/'v79-plan/read-test-Codex.py'))
arms='parse reconcile unanswered together guarded paired'.split()
@lru_cache(None)
def source(arm):
    if arm=='v79':return T['base']
    assert arm in arms
    s=T['build']('ftnvp' if arm=='paired' else 'layout')
    one=T['one']
    if arm!='unanswered':
        key='quantity=[k for k in line if _words(k)in('
        text=key.replace('if ',"if not(not write and k==self.price_key=='amount'and 'item_count'in line)and ")
        if arm in ('guarded','reconcile'):
            text=text.replace('if not(', "if k=='item_count'or not(")
        s=one(s,key,text)
    if arm in ('unanswered','together','guarded'):
        key='        self.settle(number,labels,shown,new,crowded)'
        s=one(s,key,"        if len(labels)>1 and not new and not self.list_free:self.unanswered_item=number\n"+key)
        key="        if self.refusal_stands():\n            return'the shopper still refuses the current basket'"
        s=one(s,key,key+"\n        if(n:=getattr(self,'unanswered_item',0))and not self.item(n).told:return'Unresolved buyer reply'")
    assert len(s.encode())<900000
    return s
def measure(ref,rows,arm):
    f=A['measure']
    old=f.__globals__['trial']
    try:
        f.__globals__['trial']=lambda:source(arm)
        d=f(ref,rows)
        d['new_wrong']=sorted(k for k in d['changed']if rows[k]['final']['decision']=='order'and not rows[k]['grade']and rows[k]['final']!=ref[k]['final'])
        return d
    finally:f.__globals__['trial']=old
def index(rows):return {r['scenario']+'/'+r['stub']:r for r in rows}
def run(q,arm):
    c=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
    p=q/f'arms/{arm}.py'
    if arm=='v79':assert p.read_text()==source(arm)
    else:p.write_text(source(arm))
    rows=index(c['run'](arm))
    assert len(rows)==138
    (q/f'basket-{arm}.json').write_text(json.dumps(rows,sort_keys=True))
    print(arm,sum(r['grade']for r in rows.values()),sum(r['final']['decision']=='order'and not r['grade']for r in rows.values()),flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1]).parent
    for arm in sys.argv[2:]:run(q,arm)
