"""Invoke the unchanged early audits with disposable v27 and v28 paths."""
from pathlib import Path
import sys,json,importlib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v27-plan'))

def run(name,paid):
    mod=importlib.import_module(name+'27')
    with patch.multiple(mod,create=True,v=v,ARM=ARM,PIN=PIN,SELECT="R"):
        if name in ('earlier','events'):return mod.run(['V','PY','F','R',ARM])
        if name=='preserve':return mod.run([ARM])
        if name=='coverage':return mod.run(2)
        if name=='paths':
            data=mod.measure(v.write('base'),paid)
            assert data==mod.measure(v.write(ARM),paid)
            return dict(data,base=v.PIN,trial=PIN)
        if name in ('post','empty'):return mod.run()
        if name=='scope':return mod.run(['V','W',ARM])
        raise ValueError(name)
if __name__=='__main__':print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,default=sorted))
