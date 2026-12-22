"""Compare isolated visits to mixed visits. Reconcile every differing snapshot with the starting cap."""
from pathlib import Path
import runpy,sys,json,copy
K=Path(__file__).resolve().parent
V=runpy.run_path(str(K/'trials-Codex.py'))
R,T,P=V['R'],V['T'],V['P']
def main(q,out):
    pattern='    scores={}'
    env=T['adapt'](P/'isolated-Codex.py',[(pattern,'    audit(expected,out)\n'+pattern)])
    env['audit']=audit
    env['main'](q,out)
def audit(expected,out):
    delta=R['raw'](out/'mixed-combined-Codex.json.xz')
    assert len(delta)==64
    details={}
    for key,v in delta.items():
        w=copy.deepcopy(expected[key])
        prior=w['visit']['states']
        now=v['visit']['states']
        changes=[]
        for i,(before,after)in enumerate(zip(prior,now,strict=True)):
            if before!=after:
                assert before['ceiling'] is None and after['ceiling'] and after['ceiling']==prior[0]['ceiling'],(key,i,before,after,prior[0])
                before['ceiling']=after['ceiling']
                changes.append(i)
        assert changes and w==v,key
        details[key]=[changes,prior[0]['ceiling']]
        expected[key]=w
    assert R['sha'](R['pack'](expected))==json.loads((out/'mixed-combined-Codex.json').read_text())['digest']
    R['save'](out,'caps',details,dict(cases=len(details),states=sum(len(v[0])for v in details.values())))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
