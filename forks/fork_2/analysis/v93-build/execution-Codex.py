"""Trace reachability and audit money and edit decisions independently on actual agent bytes."""
from pathlib import Path
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J.parent/'v93-plan/matrix-Codex.py'))
T=M['T']
def inspect(source):
    assert source.read_text()==T['build']('guard93')and sys.gettrace()is None
    m,cs,_=M['cases']('fresh')
    data=M['unpack'](J.parent/'v93-plan/matrix-fresh-Codex.json.xz')
    rows=data['control']|data['delta']['guard93']
    pair=m['H']['FIX']['load'](str(source))
    cls=pair[0].Loom
    code=cls.note_reply.__code__
    assert code.co_firstlineno==7904
    observed={}
    for k,c in cs.items():
        if not k.endswith('/movement/shared/direct/sparse/tight')or c['shape']not in ('held','partial'):continue
        hits=[]
        def trace(frame,event,arg):
            if frame.f_code is code:
                if event=='line'and 8196<=frame.f_lineno<=8198:hits.append(frame.f_lineno)
                return trace
        sys.settrace(trace)
        try:r=m['visit'](pair,c)
        finally:sys.settrace(None)
        assert M['pack'](r)==M['pack'](rows[k])
        first=r['frames'][1]
        assert (8197 in hits)==(8198 in hits)==first['paused']
        if c['script'] in ('failed','supplier','quote'):assert 8197 not in hits
        else:assert 8197 in hits
        if c['script']in ('strict-first','strict-last'):assert first['ceiling']==(c['due'],True)
        if c['script']in ('tight-first','tight-last'):assert first['ceiling']==(c['due']-1,False)
        if c['script']=='zero':assert first['ceiling']==(0,False)
        observed[k]=dict(lines=hits,cap=first['ceiling'],paused=first['paused'],paid=r['result']['paid'],
            sent=[v['role']for v in r['actions']],digest=M['sha'](M['pack'](r)))
    assert len(observed)==48
    return observed
if __name__=='__main__':
    data=inspect(Path(sys.argv[1]))
    raw=json.dumps(data,sort_keys=True,indent=1)+'\n'
    if len(sys.argv)==3:Path(sys.argv[2]).write_text(raw)
    else:assert raw==(J/'execution-Codex.json').read_text()
    print(len(data),'independent paths')
