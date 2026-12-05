"""Independent unknown-adjunct probes; only new outputs are written."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
import test_multi_r7_remediation as T
rows=[]
for name in ('agent.py','alternate.py'):
    target=ROOT/'implementations/multi_optimizer'/name
    for adjunct in ('calmly','glorpishly','secretly'):
        first="Yes, let's "+adjunct+' proceed with that proposal.'
        interpret=lambda q,k,v:T.interpreted(target,q,v)
        world=T.h.World([T.h.product('a','Widget A',30)],T.QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
        result=T.execute(target,world,T.compiled(),interpret=interpret,reject=T.semantic_proxy(target,interpret))
        rows.append({'candidate':name,'first':first,'purchases':world.purchases,'messages':world.messages,'error':result.error,'hung':result.hung})
print(json.dumps(rows,indent=2))
