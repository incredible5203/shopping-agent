"""Reload the agent for each seller panel and compare every observation to the mixed order."""
import runpy,sys,json
from pathlib import Path
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
def main(q,out):
    groups,_=P['E']['groups']()
    old=P['raw'](K/'base-visits-Codex.json.xz')['rows']
    choice=json.loads((q/'choice.json').read_text())
    final=old|P['raw'](K/(choice+'-visits-Codex.json.xz'))['rows']
    stats={}
    for arm,expected in [('base',old),(choice,final)]:
        path=q/f'arms/{arm}.py'
        assert P['sha'](path.read_bytes())==json.loads((K/(arm+'-visits-Codex.json')).read_bytes())['program']['sha256']
        for n,(api,cases)in groups.items():
            pair=api['FIX']['load'](str(path))
            rows={}
            for key,case in cases.items():
                v=json.loads(P['pack'](api['visit'](pair,case)))
                full=n+'/'+key
                rows[full]=dict(visit=v,errors=sorted(set(api['errors'](case,v))))
                assert rows[full]==expected[full],(arm,full)
            stats.setdefault(arm,{})[n]=dict(n=len(rows),digest=P['sha'](P['pack'](rows)))
            print(arm,n,len(rows),flush=True)
    (out/'separate-Codex.json').write_text(json.dumps(stats,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
