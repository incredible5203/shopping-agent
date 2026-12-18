"""Decompose the approval digest of the protected v7 prefix comparison."""
import json,sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy26 import ARM,v

def run(codes):
    api=runpy.run_path(str(v.HERE.parent/'v5-plan/approval/probe.py'))
    ref=v.c.read(v.HERE.parent/'v5-build/out/source.json')['integrated']['approval']
    result={}
    for code in ('base',*codes):
        a=api['events'].load(v.write(code))
        groups={}
        for name,fn in [('entry','entries'),('seeded','seeded'),('ending','ending')]:
            data=api[fn](a)
            digest=api['digest'](data)
            if code=='base':
                assert digest==ref[name]
                changes={}
            else:
                old=result['base']['groups'][name]['rows']
                assert old.keys()==data.keys()
                changes={k:dict(before=old[k],after=r) for k,r in data.items() if old[k]!=r}
            groups[name]=dict(digest=digest,n=len(data),passed=sum(r['passed'] for r in data.values()),changes=changes)
            if code=='base':groups[name]['rows']=data
        result[code]=dict(sha256=a.source_digest,groups=groups)
    return result
if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),sort_keys=True))
