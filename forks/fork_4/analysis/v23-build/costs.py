"""Locate extra model calls without changing a proposed action or buyer response."""
import sys,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent23 as checks
from independent23 import b,v,api,FILES,CONTROL

def run(name):
    target=v.c.read(b.HERE/'out'/('new-'+name+'.json'))
    out={}
    shop=api['Shop'] if name=='items' else checks.delivery22.a.api['Shop']
    original=shop.run
    def capture(q):
        result=original(q)
        seen.append(dict(phases=result['phases'],usd=result['usd'],blocked=result['blocked'],wire=result['wire']))
        return result
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':b.actual(path)
        seen=[]
        with patch.object(shop,'run',capture):
            rows=getattr(checks,name)(api['load'](path))
        assert json.loads(json.dumps(rows))==target[label]['rows'] and len(rows)==len(seen)
        out[label]={}
        for (k,r),detail in zip(rows.items(),seen,strict=True):
            assert detail['wire']==r['wire'] and r['calls']==len(detail['phases'])==round(detail['usd']/.00015)
            if target['base']['rows'][k]['calls']<target['source']['rows'][k]['calls']:
                out[label][k]=detail
    assert out['source']==out['distribution']
    return out

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
