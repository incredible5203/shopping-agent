"""Recheck the three simultaneous helper renames before either functional change."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
P=J.parent/'v106-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(P/'recheck/prior-Codex.py'))
q=Path(sys.argv[1])
raw=I['replace_names']((I['F']/'agent_v105.py').read_bytes(),I['aliases'])
f=q/'names.py'
f.write_bytes(raw)
deck,_=R['source']('contrast')
base=R['D']['unpack'](P/'contrast-Codex.json.xz')['base']
rows={n+'/'+k:t for n,g in base.items()for k,t in g.items()}
R['run'].__globals__.update(path=f,decks={'contrast':(deck,rows)})
assert R['run'](('contrast',2))[2]==dict(visits=1522,digest=I['sha'](R['pack'](rows)))
