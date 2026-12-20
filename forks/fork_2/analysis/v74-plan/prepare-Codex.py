"""Supply the original controls to the shared historical runners."""
from pathlib import Path
import runpy,sys,json
j=Path(sys.argv[1])
a=Path('forks/fork_2/analysis')
data=json.loads((j/'sources.json').read_bytes())
data['control']=json.loads((a/'v73-plan/sources-Codex.json').read_bytes())['control']
T=runpy.run_path(str(a/'v73-plan/trials-Codex.py'))
v=(a.parent/'agent_v72.py').read_text()
for name,src in (('u72',v),('c',T['build'](v,'c')),('base',T['T']['B']['control']()),('u58',(a.parent/'agent_v58.py').read_text())):
    raw=src.encode()
    (j/'arms'/(name+'.py')).write_bytes(raw)
    data['trials'][name]=dict(bytes=len(raw),room=899999-len(raw),sha256=T['H'](src))
assert data['control']==data['trials']['base']['sha256']
(j/'sources.json').write_text(json.dumps(data,sort_keys=True))
