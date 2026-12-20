"""Reproduce the planned veto, then limit its reach to the first instruction after one opening sentence."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
B=Path(__file__).parent
I=B.parent/'v76-plan'
G=runpy.run_path(str(I/'trials-Codex.py'))
pin=G['pin']
base=G['base']
def build(name='directrule'):
    if name!='directrule':return G['build'](name)
    return G['one'](G['build']('k'),r'[.!?] before you (pay|order|check out), [^.!?]+ total',r'^[^.!?]+\. before you (pay|order|check out), [^.!?]+ total')
def generate(folder,names):
    (folder/'arms').mkdir(parents=True,exist_ok=True)
    records=dict(control=pin,trials={})
    for name in names:
        raw=build(name).encode()
        h=sha256(raw).hexdigest()
        print(name,len(raw),h,flush=True)
        assert len(raw)<900000
        compile(raw,'agent.py','exec')
        (folder/f'arms/{name}.py').write_bytes(raw)
        records['trials'][name]=dict(bytes=len(raw),room=899999-len(raw),sha256=h)
    (folder/'sources.json').write_text(json.dumps(records,sort_keys=True))
if __name__=='__main__':generate(Path(sys.argv[1]),sys.argv[2:])
