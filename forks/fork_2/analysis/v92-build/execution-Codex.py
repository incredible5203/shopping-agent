"""Measure edited line execution and preserve the matching complete buyer records."""
from pathlib import Path
import runpy,json,lzma,sys
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J.parent/'v92-plan/dialogue-Codex.py'))
T=G['T']
def inspect(source):
    assert source.read_text()==T['build']('terms92')and sys.gettrace()is None
    m,cs=G['cases']('currency')
    data=G['unpack'](J.parent/'v92-plan/dialogue-currency-Codex.json.xz')
    prior=data['base']|data['delta']['terms92']
    pair=m['FIX']['load'](str(source))
    code=pair[0].Loom.note_reply.__code__
    assert code.co_firstlineno==7903
    keys={}
    for k,c in cs.items():keys.setdefault(c['script'],k)
    wanted={7905,8190,8191,8192,8193,8194,8202,8203,8204,8205,8206}
    record={}
    for k in keys.values():
        hits=set()
        def trace(frame,event,arg):
            if frame.f_code is code:
                if event=='line'and frame.f_lineno in wanted:hits.add(frame.f_lineno)
                return trace
        sys.settrace(trace)
        try:r=m['visit'](pair,cs[k])
        finally:sys.settrace(None)
        assert G['pack'](r)==G['pack'](prior[k])
        record[k]=dict(lines=sorted(hits),paid=r['result']['paid'],digest=G['sha'](G['pack'](r)))
    assert set().union(*(set(x['lines'])for x in record.values()))==wanted
    return record
if __name__=='__main__':
    source=Path(sys.argv[1])
    record=inspect(source)
    raw=json.dumps(record,sort_keys=True,indent=1)+'\n'
    if len(sys.argv)>2:Path(sys.argv[2]).write_text(raw)
    else:assert raw==(J/'execution-Codex.json').read_text()
    print(len(record),'paths matched')
