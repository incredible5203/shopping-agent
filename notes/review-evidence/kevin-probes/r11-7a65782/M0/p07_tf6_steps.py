"""Public TF6 request/tools (team's own adapter + synthetic catalog); count steps and sweep max_steps."""
import sys, os, types, importlib.util, json, copy
T='/work/_tensor/oro/private/oro/tests'; sys.path.insert(0,T); os.environ['ORO_PARITY_ARTIFACTS']='0'
sys.path.insert(0,'/work/_tensor/oro/public/oro')
from r3_tf6_world import RecordedTF6World
import test_multi_r3_remediation as m3
class MP:
    def __init__(self): self.undo=[]
    def setattr(self,obj,name,val): self.undo.append((obj,name,getattr(obj,name))); setattr(obj,name,val)
    def setitem(self,d,k,v): d[k]=v
def load():
    spec=importlib.util.spec_from_file_location('m0_%d'%len(sys.modules),'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py')
    mod=importlib.util.module_from_spec(spec); sys.modules[spec.name]=mod; spec.loader.exec_module(mod); return mod
for mode in ('normal','stockout','different_model'):
    for ms in (30,14,12,10,9,8,7):
        w=RecordedTF6World(mode); w.max_steps=ms
        orig=w.episode
        def ep(orig=orig,ms=ms):
            e=orig(); e['environment']['policy_view']['max_steps']=ms; return e
        w.episode=ep
        try:
            m3.run_recorded_tf6(load(),MP(),w)
        except AssertionError as e:
            pass
        print(f'{mode:16s} max_steps={ms:2d} outcome={w.outcome:10s} steps={len(w.calls)} acts={[c["name"] for c in w.calls]}')
