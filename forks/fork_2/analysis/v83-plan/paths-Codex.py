"""Log true action boundaries. Instrument return values without supplying approvals or modifying inputs."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
G=runpy.run_path(str(J/'contrast-Codex.py'))
A=J.parent
R=runpy.run_path(str(A/'v82-plan/paths-Codex.py'))
E=runpy.run_path(str(A/'v81-plan/evidence-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
def trace(path):
    pair=G['H']['F']['load'](str(path))
    cls=pair[0].Loom
    names=['note_reply','record_spending','purchase_hold','whole_cart','fill_facts','cart_basket','refusal_stands']
    old={name:getattr(cls,name)for name in names}
    def state(ep):
        return {k:getattr(ep,k,None)for k in ('msg_used','mandate','pay_term','delivery_turn','delivery_term','trait_at',
            'cancelled_order','reply_failed','checkout_blocked','step')}
    def watch(name):
        def invoke(self,*args,**kw):
            entry=dict(name=name,before=state(self))
            if name=='note_reply':entry['question']=args[3]
            if name=='record_spending':entry['source']=args[1]
            seen.append(entry)
            result=old[name](self,*args,**kw)
            entry['after']=state(self)
            if name in ('purchase_hold','refusal_stands'):entry['reason']=result
            return result
        return invoke
    out={}
    try:
        for name in names:setattr(cls,name,watch(name))
        for key in G['rules']:
            seen=[]
            row=G['H']['one'](pair,key,'kit',0,'direct')
            out[key]=dict(trace=seen,row=row)
    finally:
        for name,method in old.items():setattr(cls,name,method)
    return out
def report(q,a):
    path=q/f'arms/{a}.py'
    assert path.read_text()==T['build'](a)
    pair=G['H']['F']['load'](str(path))
    return dict(episodes=trace(path),rejects=R['R']['rejects'](path),retry=R['retry'](pair),facts=R['R']['F']['study'](path),roles=E['run'](path))
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=report(q,arm)
        (q/f'evidence-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data['episodes']),flush=True)
