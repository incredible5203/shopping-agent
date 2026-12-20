"""Intervene on source freshness for one explicit, single-valued property. No payment or scheduling changes."""
import sys,json,runpy
from pathlib import Path
from itertools import product
T=runpy.run_path(str(Path(__file__).parent.parent/'v76-plan/facts-Codex.py'))
variants=dict(same='color: white',case='Color: White',british='colour: white',paraphrase='color: must be white')
def trial(pair,n,known,state,form,mode):
    ep,_,amount=T['scenario'](pair,n,known)
    old='color: white'
    need=lambda text:dict(needs=[dict(item=1,need=text)])
    ep.take_heard(need(old),[])
    if state!='active':ep.take_heard(dict(drop=[dict(item=1,property='color')]),[])
    assert ep.send([(1,'',f'The order total is {amount} US cents. May I place the order?')],1)
    assert not ep.purchase_duty_hold()
    before=ep.approval_context()
    value=variants[form]
    if mode!='raw':value=T['filter_need'](ep,1,value,'value')
    if mode=='revive' or mode=='source' and state=='fresh':
        if value in ep.item(1).dropped:ep.item(1).dropped.remove(value)
    if mode!='source' or state!='stale':ep.take_heard(need(value),[])
    active=ep.needs_now()
    changed=before!=ep.approval_context()
    hold=bool(ep.purchase_duty_hold())
    right=(bool(active)==(state!='stale') and len(active)<=1 and changed==hold==(state=='fresh'))
    return dict(right=right,changed=changed,held=hold,active=active)
def run(path):
    pair=T['B']['F']['load'](str(path))
    return {mode:{'/'.join(map(str,j)):trial(pair,*j,mode) for j in product((1,3),(0,1),('active','fresh','stale'),variants)}
            for mode in ('raw','active','revive','source')}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for name in sys.argv[2:]:
        data=run(root/'arms'/(name+'.py'))
        (root/('lifecycle-'+name+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(name,[(k,sum(v['right'] for v in group.values())) for k,group in data.items()],flush=True)
