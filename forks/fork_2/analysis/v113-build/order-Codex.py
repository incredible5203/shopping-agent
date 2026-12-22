"""Recheck both visit orders against every retained pre-dispatch and store value. Keep any first mismatch."""
from pathlib import Path
import sys,json,lzma,difflib,hashlib,time
J=Path(__file__).resolve().parent
src=J.parent/'v112-plan/entry-Codex.py'
q,out=map(Path,sys.argv[1:3])
old=json.loads(lzma.open(src.with_suffix('.json.xz')).read())['rows']['selected']
env=dict(__file__=str(src))
exec(compile(src.read_text().split('allrows={}')[0],str(src),'exec'),env)
# The historical entry runner otherwise treats 'base' as v111. Bind each oracle to v112.
for label,group in [('rows','main'),('adverse','adverse')]:
    env['old'][label]['joint']={k:v['outcome'] for k,v in old[group].items()}
def pack(data):return json.dumps(data,sort_keys=True,indent=1)
checks=[]
for arm in ('selected','base','compact','selected'):
    for reverse in (True,False):
        start=time.monotonic()
        result=env['run'](arm,reverse)
        raw=pack(result)
        obs=json.loads(raw)
        bad=[(g,k)for g in old for k in old[g]if old[g][k]!=obs[g][k]]
        print(arm,reverse,len(bad),round(time.monotonic()-start,1),flush=True)
        for g,k in bad[:2]:
            print(g,k,'\n'.join(difflib.unified_diff(pack(old[g][k]).splitlines(),pack(obs[g][k]).splitlines(),n=1))[:1700],flush=True)
        checks.append(dict(arm=arm,reverse=reverse,count=sum(map(len,obs.values())),digest=hashlib.sha256(raw.encode()).hexdigest(),failures=bad))
(out/'order-Codex.json').write_text(pack(checks)+'\n')
assert all(v['count']==252 and not v['failures'] for v in checks)
assert len({v['digest']for v in checks})==1
