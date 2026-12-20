"""Inject interpreted facts at take_heard. Study identity, revision and target independently of model extraction."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
M=runpy.run_path(str(J.parent/'v79-build/music-Codex.py'))
A='color: navy'
B='color: sand'
C='colour: Navy'
def fact(i,s):return dict(needs=[dict(item=i,need=s)])
def remove(i,kind='drop'):return {kind:[dict(item=i,property='color')]}
# Each expected state is defined over explicit color facts. Ambiguous item references have no effect.
cases={
 'repeat':([fact(1,A),fact(1,A)],[(1,A)]),
 'spelling':([fact(1,A),fact(1,C)],[(1,A)]),
 'drop':([fact(1,A),remove(1)],[]),
 'reinstate':([fact(1,A),remove(1),fact(1,A)],[(1,A)]),
 'replace':([fact(1,A),remove(1)|fact(1,B)],[(1,B)]),
 'change later':([fact(1,A),remove(1),fact(1,B)],[(1,B)]),
 'free after answer':([fact(1,A),remove(1,'free')],[]),
 'distinct goods':([fact(1,A),fact(2,A),remove(1)],[(2,A)]),
 'unknown':([fact(0,A)],[]),
 'past end':([fact(4,A)],[]),
 'drop unknown':([fact(1,A),remove(0)],[(1,A)]),
 'independent':([fact(1,A),fact(2,B),remove(2)|fact(2,A)],[(1,A),(2,A)])}
def model(events):
    # Diagnostic only. Inputs here are limited to unambiguous replacements and a closed set of color terms.
    active={}
    for event in events:
        for kind in ('drop','free','needs'):
            for e in event.get(kind,[]):
                i=e['item']
                if type(i)is not int or i not in (1,2,3):continue
                if kind!='needs':active.pop(i,None)
                elif e['need']in (A,B,C):active[i]=A if e['need']==C else e['need']
    return sorted(active.items())
def study(path):
    pair=M['F']['load'](str(path))
    out={}
    for name,(events,expected)in cases.items():
        ep,store,lines,due=M['G']['start'](pair,3,M['BASIC'],[M['I']],0)
        assert not ep.needs_now() and ep.run_cart(lines.copy(),[],1)
        count=len(store.calls)
        states=[]
        history=[]
        for event in events:
            before=ep.approval_context()
            ep.take_heard(event,history)
            after=ep.approval_context()
            assert before[:2]+before[3:]==after[:2]+after[3:]and len(store.calls)==count
            states.append(dict(requirements=ep.needs_now(),context_changed=before!=after))
        assert model(events)==expected
        out[name]=dict(states=states,expected=expected,correct=ep.needs_now()==expected)
    return out
if __name__=='__main__':
    q=Path(sys.argv[1])
    d={k:study(q/f'arms/{k}.py')for k in ('v79','ftnvp')}
    assert d['v79']==d['ftnvp']
    print(json.dumps(d['v79'],sort_keys=True))
