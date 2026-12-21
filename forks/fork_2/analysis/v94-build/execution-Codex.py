"""Assert physical outcome and branch reachability on independent nursery visits."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
N=runpy.run_path(str(J/'nursery-Codex.py'))
def inspect(source):
    assert source.read_text()==N['T']['build']('linked94')and sys.gettrace()is None
    data=N['G']['unpack'](J/'nursery-Codex.json.xz')['linked94']
    pair=N['H']['FIX']['load'](str(source))
    code=pair[0].Loom.note_reply.__code__
    assert code.co_firstlineno==7906
    seen=set()
    out={}
    for k,c in N['cases']().items():
        if not k.endswith('/movement/shared/direct/sparse'):continue
        hits=[]
        def trace(f,event,arg):
            if f.f_code is code:
                if event=='line'and 8198<=f.f_lineno<=8214:
                    hits.append([f.f_locals['turn'],f.f_lineno])
                    seen.add(f.f_lineno)
                return trace
        sys.settrace(trace)
        try:row=N['visit'](pair,c)
        finally:sys.settrace(None)
        assert N['pack'](row)==N['pack'](data[k])
        replies=[f for f in row['frames']if f['phase']=='reply']
        if c['script'] in ('same','late-wait','revoke','lost-same'):
            assert replies[-1]['guard'] and row['result']['end']=='refuse'
        if c['script'] in ('same-go','retry','restart','joint'):
            assert not replies[-1]['guard'] and row['result']['paid']==c['due']
        assert ([1,8203]in hits)==(c['script']!='literal')
        out[k]=dict(lines=hits,holds=[f['guard']for f in replies],actions=[a['role']for a in row['actions']],
                    failures=sorted(N['G']['M']['faults'](c,row)),digest=N['sha'](N['pack'](row)))
    assert len(out)==114 and set(range(8198,8211))|{8214}<=seen
    return out
if __name__=='__main__':
    data=inspect(Path(sys.argv[1]))
    raw=json.dumps(data,sort_keys=True,indent=1)+'\n'
    if len(sys.argv)==3:Path(sys.argv[2]).write_text(raw)
    else:assert raw==(J/'execution-Codex.json').read_text()
    print(len(data),'independent paths')
