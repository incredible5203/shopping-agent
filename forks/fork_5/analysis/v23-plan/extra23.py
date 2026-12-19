"""Additional replay with fresh module state and a shared immutable bytecode object."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial23 import *
import limits23,extensions23,trace23,terms23,pages23
from types import ModuleType,SimpleNamespace

def replay(arm,parts):
    assert not set(parts).intersection(schedule())
    code=variant(arm)
    compiled=compile(code.encode(),'<plan>','exec',dont_inherit=True)
    def fresh(src):
        assert src==code
        a=ModuleType('simulation')
        exec(compiled,vars(a))
        a.time=SimpleNamespace(monotonic=lambda:0.,sleep=lambda t:None)
        a.random=SimpleNamespace(random=lambda:.5)
        return a
    for part in parts:
        with patch.object(ex,'load',fresh):
            if part=='limits':data=limits23.probe(code)
            elif part=='extended':data=extensions23.run(arm)
            elif part=='deadline':data=terms23.pressure(code)
            elif part=='sequence23':data=trace23.execute(arm)
            elif part=='paths23':data=trace23.execute(arm,True)
            elif part=='page_text':data=pages23.holdout(code)
            else:raise KeyError(part)
        check('data/'+arm+'/'+part+'.json.xz',data,'--record' in sys.argv)
        print(arm,part,len(data),flush=True)

if __name__=='__main__':
    args=[x for x in sys.argv[1:] if x!='--record']
    assert __debug__ and Path.cwd()==ROOT and len(args)>1
    replay(args[0],args[1:])
