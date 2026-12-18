"""Does carrying a new total like a pending charge break preserved refresh decisions?"""
from pathlib import Path
import sys,json
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy23 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v10-plan'))
import probes as p

def run():
    data={}
    for arm in ('base',ARM,ARM+'R'):
        a=p.d.f.load(v.write(arm))
        rows={}
        with patch.dict(p.d.OUTCOMES,p.RECEIPTS):
            for key in p.cases():
                if key[0]!='refresh':continue
                k='/'.join(map(str,key))
                r=p.observe(a,key)
                rows[k]=r
        if arm=='base':base=rows
        changes={k:r for k,r in rows.items() if base[k]!=r}
        data[arm]=dict(sha256=a.source_digest,n=len(rows),changes=changes,
                       preserved_changed=[k for k in changes if '/same/' in k and k.split('/')[1]=='same'],
                       digest=p.d.digest(list(rows.values())))
        if arm=='base':data[arm]['rows']=rows
    return data

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
