"""Make a single-question hold independent of a following informational question on an approved order."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K/'scopes-Codex.py'))
R,once=S['R'],S['once']
def decide(v):
    v=once(v,"((fm(reported,msg)or fm(r'i (?:'+doubt+r')|not yet',msg))or msg.endswith('?')or fm(r'i (will approve .+|do not authorize payment|approve but (please )?wait)',msg))",
            r"(fm(reported,msg)or fm(r'[^.!?]+\?|not yet|i ('+doubt+r'|will approve .+|do not authorize payment|approve but (please )?wait)',msg))")
    v=once(v,'(fm(er,msg)or fm(ship,msg)or fm(reported,msg)or fm(', "(msg.endswith('?')or fm(er,msg)or fm(ship,msg)or fm(reported,msg)or fm(")
    assert r'arrive\??|please wait' in v
    return once(v,"authorize this purchase|am (?:still )?deciding)|please wait',msg)):self.pay_term=lim","authorize this purchase|am (?:still )?deciding)',msg)):self.pay_term=lim")
def build(q,final):
    m=json.loads((q/'meta.json').read_text())
    out={}
    (final/'arms').mkdir(parents=True,exist_ok=True)
    for name,src in [('base','base'),('share','economy'),('combined','careful')]:
        b=(q/'arms'/(src+'.py')).read_bytes()
        assert R['sha'](b)==m[src]['sha256']
        if name=='combined':b=decide(b.decode()).encode()
        assert len(b)<900000
        compile(b,name,'exec')
        (final/'arms'/(name+'.py')).write_bytes(b)
        out[name]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
        print(name,out[name],flush=True)
    (final/'meta.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    return out
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
