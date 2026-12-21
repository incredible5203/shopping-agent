"""Profile the numbered agent on both sides of each matched comparison."""
from pathlib import Path
import runpy,sys,json,lzma
from collections import Counter
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'first-Codex.py'))
D,H,sha,pack=[X[k]for k in ('D','H','sha','pack')]
def run():
    source=J.parent.parent/'agent_v103.py'
    matched=D['unpack'](J/'first-Codex.json.xz')
    meta=json.loads((J/'first-Codex.json').read_bytes())
    assert meta['program']==sha(source.read_bytes()) and meta['archive']==sha((J/'first-Codex.json.xz').read_bytes())
    pair=H['load'](str(source))
    filename=pair[0].Loom.act.__code__.co_filename
    out={}
    panels={}
    for tag,v in matched.items():
        panel=tag.split('/')[1]
        if panel not in panels:panels[panel]=D['K']['panel'](panel)
        m,cs,_=panels[panel]
        results=out[tag]={}
        for side in ('failure','control'):
            item=v[side]
            events=[]
            def trace(frame,event,arg):
                code=frame.f_code
                if event=='call' and code.co_filename==filename and not code.co_name.startswith('<'):
                    caller=frame.f_back
                    within=caller is not None and caller.f_code.co_filename==filename
                    events.append((code.co_qualname,code.co_firstlineno,caller.f_lineno if within else None))
            try:
                sys.setprofile(trace)
                t=H['visit'](m,pair,cs[item['key']])
            finally:
                sys.setprofile(None)
            assert t==item['observed'],(tag,side)
            assert any(n.endswith('.act')for n,_,_ in events)
            results[side]=events
        print(tag,flush=True)
    return out,meta
def report(raw,meta):
    rows=json.loads(lzma.decompress(raw))
    result=dict(program=meta['program'],pairs=meta['archive'],archive=sha(raw),calls=0,groups={})
    assert rows.keys()==meta['pairs'].keys()
    for tag,group in rows.items():
        failure,control=[Counter(e[0]for e in group[k])for k in ('failure','control')]
        result['calls']+=failure.total()+control.total()
        result['groups'][tag]=dict(failure=len(failure),control=len(control),extra=dict(failure-control),fewer=dict(control-failure))
    return result
if __name__=='__main__':
    dst=J/'routes-Codex.json.xz'
    if sys.argv[1:]==['--check']:
        meta=json.loads((J/'first-Codex.json').read_bytes())
        assert report(dst.read_bytes(),meta)==json.loads(dst.with_suffix('').read_bytes())
    else:
        d,m=run()
        raw=lzma.compress(pack(d),preset=3)
        info=report(raw,m)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        print(info['calls'])
