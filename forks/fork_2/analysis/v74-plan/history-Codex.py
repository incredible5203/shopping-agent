"""Use only the selected source and the pinned controls for the historical comparisons."""
import sys,json,hashlib,subprocess
from pathlib import Path
k=Path(sys.argv[1])
a=sys.argv[2]
work=k/'history'
(work/'arms').mkdir(parents=True)
data=json.loads((k/'sources.json').read_bytes())
data['trials']={n:data['trials'][n]for n in ('base','u58',a)}
for n,meta in data['trials'].items():
    raw=(k/'arms'/(n+'.py')).read_bytes()
    assert len(raw)==meta['bytes']<900000 and hashlib.sha256(raw).hexdigest()==meta['sha256']
    (work/'arms'/(n+'.py')).write_bytes(raw)
(work/'sources.json').write_text(json.dumps(data))
p=Path('forks/fork_2/analysis/v59-plan')
subprocess.run(['bash',p/'regression-Codex.sh',work,p,a],check=True)
