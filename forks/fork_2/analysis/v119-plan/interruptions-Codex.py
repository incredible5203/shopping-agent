"""Recheck delayed cancellation and literal-copy hypotheses against v118 in two contrasting shop profiles."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=runpy.run_path(str(K/'panels-Codex.py'))
T=runpy.run_path(str(K.parent/'v118-plan/trials-Codex.py'))
def main(q,out):
    shops,old=P['E']['groups']()
    group={k:(api,{key:c for key,c in by.items()if key.endswith(('single/full/direct','linked/sparse/finish'))})
           for k,(api,by)in shops.items()}
    keys={n+'/'+k for n,(_,by)in group.items()for k in by}
    control={k:old[k]for k in sorted(keys)}
    all_errors={k.rsplit('/',3)[0]for k,r in old.items()if r['errors']}
    covered={k.rsplit('/',3)[0]for k,r in control.items()if r['errors']}
    assert all_errors==covered
    q.mkdir(exist_ok=True,parents=True)
    (q/'arms').mkdir(exist_ok=True)
    meta={};results={};by={}
    source=(K.parents[1]/'agent_v118.py').read_text()
    for arm in ('base','stop','write','literal','gap','gap literal','write gap literal'):
        program=T['trial'](source,arm.split())
        (q/f'arms/{arm}.py').write_text(program)
        meta[arm]=dict(sha256=P['sha'](program.encode()),bytes=len(program.encode()))
        (q/'meta.json').write_text(json.dumps(meta))
        obs=P['R']['observations'](q,arm,group)
        if arm=='base':assert obs==control
        by[arm]=P['R']['score'](group,control,obs)
        results[arm]={k:v for k,v in obs.items()if v!=control[k]}
        print(arm,by[arm]['all'],flush=True)
    P['save'](out,'interruptions',dict(keys=sorted(keys),delta=results),dict(programs=meta,by=by,groups=sorted(covered)))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
