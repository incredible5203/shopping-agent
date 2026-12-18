"""Identify the exact rows behind the inherited event digest, including ungraded fields."""
import json,sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy27 import v,ARM

def run(codes):
    entry=runpy.run_path(str(v.HERE.parent/'v5-plan/integrate.py'))
    ref=v.c.read(v.HERE.parent/'v5-build/out/source.json')['integrated']['events_digest']
    paths={code:str(v.write(code)) for code in ('base',*codes)}
    events=entry['invoke'](entry['P']/'approval/events.py',*paths.values())
    result={}
    for code,path in paths.items():
        rows=events[path]['rows']
        digest=entry['digest'](rows)
        if code=='base':
            base=rows
            assert digest==ref
        changes={}
        for before,after in zip(base,rows,strict=True):
            assert (before['group'],before['label'])==(after['group'],after['label'])
            if before!=after:changes[before['group']+'/'+before['label']]=dict(before=before,after=after)
        result[code]=dict(sha256=events[path]['sha256'],digest=digest,n=len(rows),changes=changes)
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),sort_keys=True))
