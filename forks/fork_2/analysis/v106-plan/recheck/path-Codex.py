"""Compare ordered internal decisions with uninstrumented calls and the actual buyer contract."""
from pathlib import Path
from copy import deepcopy
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'interrupt-Codex.py'))
read,sha,pack,G,H,D=[X[k]for k in ('read','sha','pack','G','H','D')]
def measure(q,arms):
    cases=X['cases']()
    keys=[k for k in sorted(cases) if '/0/kit/movement/shared/direct/detail'in k]
    print('examples',len(keys),flush=True)
    assert len(keys)==48
    summary={}
    for arm in arms:
        p=q/f'arms/{arm}.py'
        assert sha(p.read_bytes())==read(q/'meta.json')[arm]['sha256']
        pair=H['load'](str(p))
        control=H['load'](str(p))
        cls=pair[0].Loom
        trace=[]
        def snap(ep):
            names='cart_rule cart_pause cart_at fixed_at msg_used pay_term delivery_turn delivery_term mandate resumed_at reply_failed condition_stop cancelled_order'.split()
            return json.loads(json.dumps({n:vars(ep)[n]for n in names if n in vars(ep)},default=str))
        def wrap(name,f):
            def call(ep,*args,**kwargs):
                before=snap(ep)
                r=f(ep,*args,**kwargs)
                row=dict(method=name,before=before,after=snap(ep),line=f.__code__.co_firstlineno)
                if name=='purchase_hold':row['return']=r
                if name=='act':row['tool']=args[0]
                trace.append(row)
                return r
            return call
        for method in ('note_reply','purchase_hold','note_cart','act'):
            setattr(cls,method,wrap(method,getattr(cls,method)))
        for k in keys:
            trace.clear()
            c=cases[k]
            t=H['visit'](G['R']['visit'],pair,c)
            assert t==H['visit'](G['R']['visit'],control,c)
            summary.setdefault(k,dict(answers=c['answers'],target=c['target'],initial=c['initial'],arms={}))['arms'][arm]=dict(
                trace=trace.copy(),actions=[a['role']for a in t['actions']],result=t['result'],errors=sorted(G['errors'](c,t)),digest=sha(pack(t)))
    return summary
def check(raw):
    d=json.loads(lzma.decompress(raw))
    source=D['unpack'](J/'interrupt-Codex.json.xz')
    for k,r in d.items():
        assert r['answers']==source['inputs'][k]['answers']
        for arm,t in r['arms'].items():
            o=source['delta'][arm].get(k,source['base'][k])
            assert t['digest']==sha(pack(o))and t['result']==o['result']
    return dict(archive=sha(raw),cases=len(d),programs=sorted(d[next(iter(d))]['arms']))
if __name__=='__main__':
    dst=J/'path-Codex.json.xz'
    if len(sys.argv)>1:
        rows=measure(Path(sys.argv[1]),sys.argv[2:])
        dst.write_bytes(lzma.compress(pack(rows),preset=3))
        dst.with_suffix('').write_text(json.dumps(check(dst.read_bytes()),sort_keys=True,indent=1)+'\n')
    assert check(dst.read_bytes())==read(dst.with_suffix(''))
