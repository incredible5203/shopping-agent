"""Replay the v120 entry, boundary, interruption, literal, price and independent seller panels."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'replay-Codex.py'))
T=R['T']
P=R['P']
A=T['P']
prior=R['prior']
def panel(q,out,name):
    if name in ('merchant','entry'):
        fn=T['adapt'](P/'dispatch-Codex.py',[
          ("('base',movement(q),'dialogue','selected')","('base','selected')"),
          ("('base','dialogue',movement(q),'selected')","('base','selected')")])[name]
        fn(q,out)
        return
    if name=='timing':
        env=T['adapt'](A/'timing-Codex.py',[("P['raw'](K.parent/f'v118-plan/final/{title}-Codex.json.xz')","expected(title)")])
        env['expected']=prior
        env['main'](q,out,'previous','strict','selected')
        return
    if name in ('negation','holdout'):
        fn=T['adapt'](P/(name+'-Codex.py'),[("'repriced'","'strict'")])['main']
        fn(q,out)
        return
    if name=='conditions':
        env=T['adapt'](A/'conditions-Codex.py',[("if old and mode=='base':assert v==old[key],key","if mode=='base':assert v==held[key]['visit'],key")])
        for fresh in (True,False):
            d=prior('air' if fresh else 'conditions')['rows']
            env['held']=d['base']|d['selected']
            for reverse in (False,True):env['study'](q,out,['strict','selected'],fresh,reverse)
        return
    if name=='price':
        env=T['adapt'](P/'trials-Codex.py',[("E['raw'](B/'ceiling-Codex.json.xz')['rows']['joined']","expected('ceiling')['rows']['selected']")])
        env.update(expected=prior,arms=('base','strict','selected'))
        for fresh in (True,False):env['ceiling'](q,out,fresh)
        return
    if name=='isolated':
        stores,_=R['R']['E']['groups']()
        base=prior('base-visits')['rows']|prior('selected-visits')['rows']
        treatment=base|R['raw'](out/'visits-selected-Codex.json.xz')
        scores={}
        for arm,expected in [('base',base),('selected',treatment)]:
            p=q/f'arms/{arm}.py'
            assert R['sha'](p.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
            for n,(api,cases)in stores.items():
                pair=api['FIX']['load'](str(p))
                rows={}
                for k,c in cases.items():
                    v=json.loads(R['pack'](api['visit'](pair,c)))
                    full=n+'/'+k
                    rows[full]=dict(visit=v,errors=sorted(set(api['errors'](c,v))))
                    assert rows[full]==expected[full],(arm,full)
                scores.setdefault(arm,{})[n]=dict(n=len(rows),digest=R['sha'](R['pack'](rows)))
                print(n,arm,len(rows),flush=True)
        (out/'isolated-Codex.json').write_text(json.dumps(scores,sort_keys=True,indent=1)+'\n')
        return
    raise ValueError(name)
if __name__=='__main__':panel(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
