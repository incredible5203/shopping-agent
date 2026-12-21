"""Keep the eleven unchanged controls and independently check all 96 lantern transcripts."""
from pathlib import Path
import runpy,sys,json
from concurrent.futures import ProcessPoolExecutor
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'implement-Codex.py'))
A=G['F']/'analysis'
C=runpy.run_path(str(A/'v59-plan/controls-Codex.py'))
def check(old,diff):
    assert len(old)==96 and len(diff)==36 and diff.keys()<=old.keys()
    removed=shortened=saved=0
    for k,(b,t) in diff.items():
        assert b==old[k]
        assert dict(b,**{j:t[j]for j in ('models','actions','calls','cost')})==t
        assert t['models']==b['models'][:len(t['models'])]and t['cost']<=b['cost']
        saved+=len(b['models'])-len(t['models'])
        shortened+=int(t['models']!=b['models'])
        assert b['calls'][-1]==['end_without_buying',dict(reason='Sorry, nothing in the store meets all of your requirements, so I am not buying anything.')]
        assert t['calls'][-1]==['end_without_buying',dict(reason='No order placed.')]
        assert t['calls'][:-1]==b['calls'][:5] and t['actions']==b['actions'][:5]+[b['actions'][-1]]
        if len(b['calls'])>6:
            assert b['calls'][5:-1]==[['search_items',dict(query='lanterns')]]
            removed+=1
    assert (removed,shortened,saved)==(12,24,144)
    new=old|{k:t for k,(b,t) in diff.items()}
    return dict(cases=len(old),digest=C['BASE']['D'](new))
def measure(job):
    mode,q,a=job
    if mode!='lantern':return C['measure'](job)
    p=q/'arms/terms96.py'
    assert G['sha'](p.read_bytes())==G['PIN']
    s=C['load'](A/'v51-build','independent')
    ag=s['FIX']['F']['load'](str(p))
    rows=json.loads(json.dumps({key:s['play'](ag,*v)for key,v in s['cases']().items()}))
    old=C['BASE']['read'](A/'v51-build','independent')['rows']['v51']
    assert old.keys()==rows.keys()and C['BASE']['D'](old)==C['prior'][mode][mode]['digest']
    delta={k:[old[k],v]for k,v in rows.items()if v!=old[k]}
    assert delta==G['read'](J.parent/'v95-build/lantern-Codex.json')
    return dict(summary={mode:check(old,delta)},changes=dict(lantern=delta),flags={})
if __name__=='__main__':
    assert sys.argv[2]=='terms96'
    C['main'].__globals__['measure']=measure
    print(json.dumps(C['main'](Path(sys.argv[1]),'terms96'),sort_keys=True))
