"""Recreate all 3,880 v118 controls in the original line insertion order."""
from pathlib import Path
import runpy
J=Path(__file__).resolve().parent
P=J.parent/'v118-plan'
E=runpy.run_path(str(P/'fixtures-Codex.py'))
R=E['R']
pack,sha,raw,save=[R[k]for k in ('pack','sha','raw','save')]
def groups():
    g,_=E['groups']()
    old=raw(P/'base-visits-Codex.json.xz')['rows']|raw(P/'narrow-visits-Codex.json.xz')['rows']
    g['late']=E['aqua'](runpy.run_path(str(P/'late-Codex.py'))['cases'])
    d=raw(P/'final/late-Codex.json.xz')
    assert g['late'][1]==d['inputs']
    old.update({'late/'+k.split('/',1)[1]:v for k,v in d['rows']['selected'].items()})
    assert len(old)==3880
    return g,old
if __name__=='__main__':print({k:len(v[1])for k,v in groups()[0].items()})
