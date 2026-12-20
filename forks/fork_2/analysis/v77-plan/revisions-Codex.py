"""Probe whether a repeated value can be reintroduced after explicit withdrawal."""
import runpy,sys,json
from pathlib import Path
from itertools import product
P=Path(__file__).parent
T=runpy.run_path(str(P.parent/'v76-plan/facts-Codex.py'))
def run(path):
    pair=T['B']['F']['load'](str(path))
    rows={}
    for n,key,value,owner in [(n,k,v,i)for n in (1,3)for k,v,i in
      [('repeat','color: white',1),('case','Color: White',1),('spelling','colour: white',1),
       ('paraphrase','color: must be white',1),('negative','color: not white',1),
       ('change','color: black',1),('other','color: white',2)] if i<=n]:
        ep,_,due=T['scenario'](pair,n,1)
        ep.take_heard(dict(needs=[dict(item=1,need='color: white')]),[])
        ep.take_heard(dict(drop=[dict(item=1,property='color')]),[])
        assert not ep.needs_now()
        assert ep.send([(1,'',f'The order total is {due} US cents. May I place the order?')],1)
        assert not ep.purchase_duty_hold()
        before=ep.approval_context()
        ep.take_heard(dict(needs=[dict(item=owner,need=value)]),[])
        rows[f'{n}/{key}']=dict(held=bool(ep.purchase_duty_hold()),needs=ep.needs_now(),
                              changed=ep.approval_context()!=before,wanted=[owner,value])
    return rows
if __name__=='__main__':
    root=Path(sys.argv[1])
    for name in sys.argv[2:]:
        data=run(root/'arms'/(name+'.py'))
        (root/('revisions-'+name+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(name,len(data),[k for k,v in data.items() if not v['held']],flush=True)
