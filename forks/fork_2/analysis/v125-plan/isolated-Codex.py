"""Compare isolated visits to mixed visits. Reconcile every differing snapshot with the starting cap."""
from pathlib import Path
import runpy,sys,json,copy
K=Path(__file__).resolve().parent
V=runpy.run_path(str(K.parent/'v123-plan/trials-Codex.py'))
R,T,P=V['R'],V['T'],V['P']
def main(q,out):
    pattern='    scores={}'
    env=T['adapt'](P/'isolated-Codex.py',[(pattern,'    audit(expected,out)\n'+pattern)])
    env['audit']=audit
    # The inherited dispatcher only allowed cart-direction fixes. Bind exactly the seven strict equalities.
    def bind(path,changes):
        assert path.name=='dispatch-Codex.py'
        old="if old!=t:assert old['group']=='cart-delta' and old['baseline']!=old['expected']==t['baseline']"
        new="""if old!=t:assert old['group']==t['group']=='price' and old['key']==t['key'] in {str(n)+'/True/0'for n in (29,57,58,113,114,115,116)} and old['baseline'] and old['expected']==t['expected']==t['baseline']==False
            assert rows==data['base']['rows']
            assert sum(x!=y for x,y in zip(data['base']['boundaries'],contracts,strict=True))==7"""
        return T['adapt'](path,changes+[(old,new)])
    env['T']=dict(T,adapt=bind)
    env['main'](q,out)
def audit(expected,out):
    delta=R['raw'](out/'mixed-combined-Codex.json.xz')
    assert len(delta)>0
    details={}
    for key,v in delta.items():
        w=copy.deepcopy(expected[key])
        prior=w['visit']['states']
        now=v['visit']['states']
        changes=[]
        for i,(before,after)in enumerate(zip(prior,now,strict=True)):
            if before!=after:
                for attr in ('guard','ceiling'):
                    a,b=before[attr],after[attr]
                    if a==b:continue
                    if attr=='guard':assert a is False and b is True
                    else:assert a is None and b and b==prior[0]['ceiling']
                    changes.append((i,attr))
                    before[attr]=b
                assert before==after,(key,i)
        assert changes and w==v,key
        details[key]=[changes,prior[0]['ceiling']]
        expected[key]=w
    assert R['sha'](R['pack'](expected))==json.loads((out/'mixed-combined-Codex.json').read_text())['digest']
    R['save'](out,'caps',details,dict(cases=len(details),states=sum(len(v[0])for v in details.values())))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
