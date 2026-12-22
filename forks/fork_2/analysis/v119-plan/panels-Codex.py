"""Replay complete physical visits and classify the first divergence from frozen v118."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
K=Path(__file__).resolve().parent
E=runpy.run_path(str(K/'fixtures-Codex.py'))
R=E['R']
sha,pack,save,raw=[R[k]for k in ('sha','pack','save','raw')]
def run(q,out,arm,reverse=False):
    stores,control=E['groups']()
    target=R['observations'](q,arm,stores,reverse)
    assert len(target)==3880
    inputs={n:g for n,(api,g)in stores.items()}
    if arm=='base':
        assert all(target[k]==v for k,v in control.items())
        assert (q/'arms/base.py').read_bytes()==(K.parents[1]/'agent_v118.py').read_bytes()
        b=target
    else:
        previous=raw(out/'base-visits-Codex.json.xz')
        assert inputs==previous['inputs']
        b=previous['rows']
    by=R['score'](stores,b,target)
    meta=json.loads((q/'meta.json').read_bytes())[arm]
    body=dict(inputs=inputs,rows=target)if arm=='base'else dict(rows={k:v for k,v in target.items()if b[k]!=v})
    digest=sha(pack(target))
    if reverse:
        assert target==b|raw(out/(arm+'-visits-Codex.json.xz'))['rows']
        print('reverse',arm,digest,flush=True)
        return
    save(out,arm+'-visits',body,dict(program=meta,by=by,digest=digest))
    print(arm,by['all'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],'--reverse'in sys.argv)
