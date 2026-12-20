"""Replay the former conflict and timing interventions on identical underlying stores."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orders46 import *
def prior(m,k):
    source=cost42 if k=='timing' else conflict42
    return [cost42.one(m,*c) for c in source.designs()]
def check(a):
    m=f.store.load(a)
    out={k:prior(m,k) for k in ('conflict','timing')}
    print(a,{k:sum(x['grade'] for x in v) for k,v in out.items()},flush=True)
    return out
if __name__=='__main__':
    setup_env(Path(sys.argv[1]))
    keys=sys.argv[2:] or ['B','E','RED','C','CE','CREDP','W','REDJ','CJ','CREDPJ','CREDKPJ','WJ','CREDPJH','CREDPJHA','CREDPJHAV','CREDPJHAVQ']
    with ProcessPoolExecutor(3) as pool:
        out=dict(zip(keys,pool.map(check,keys)))
    if len(sys.argv)>2:
        old=packed('contrast.json.xz')
        for k,r in out.items():assert json.loads(json.dumps(r))==old[k]
    else:write('contrast.json.xz',out)
