"""Locate the first changed field in the protected v15 closure and reserve controls."""
from pathlib import Path
import json,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate27 as v
sys.path[:0]=[str(v.HERE.parent/'v15-build'),str(v.HERE.parent/'v15-plan')]
import closure15 as c, reserve15 as r

def run(codes):
    report={}
    for source,forms,inputs in [('closure15',c.MORE,c.cases),('reserve15',r.RESERVE,r.inputs)]:
        expected=v.c.read(v.HERE.parent/'v15-plan/out'/(source+'.json'))['arms']['KOTUCL']['digest']
        keys=list(inputs())
        arms=report[source]={}
        with patch.dict(c.h.FORMS,forms):
            for code in ('base',*codes):
                a=c.d.f.load(v.write(code))
                rows=[c.h.observe(a,k) for k in keys]
                digest=c.d.digest(rows)
                if code=='base':
                    base=rows
                    assert digest==expected
                delta={'/'.join(map(str,k)):dict(before=b,after=t) for k,b,t in zip(keys,base,rows,strict=True) if b!=t}
                arms[code]=dict(n=len(rows),digest=digest,sha256=a.source_digest,delta=delta)
                print(source,code,len(delta),list(delta)[:3],file=sys.stderr,flush=True)
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),sort_keys=True))
