"""Narrow attribute-only consent after replaying bare assent, a pronoun and an adverb."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
def build(q,r):
    m=json.loads((q/'meta.json').read_text())
    out={}
    (r/'arms').mkdir(parents=True,exist_ok=True)
    for name in ('base','share','combined'):
        b=(q/'arms'/(name+'.py')).read_bytes()
        assert T['I']['sha'](b)==m[name]['sha256']
        if name=='combined':
            b=T['once'](b.decode(),r'(only )?(the )?(?!.*\b(order|payment|purchase|checkout|pay|authorize)\b)',
                r'(only (the )?|the )(?!(order|payment|purchase|checkout|cart|basket|transaction)\b)').encode()
        compile(b,name,'exec')
        assert len(b)<900000
        out[name]=dict(bytes=len(b),room=899999-len(b),sha256=T['I']['sha'](b))
        print(name,out[name],flush=True)
        (r/'arms'/(name+'.py')).write_bytes(b)
    (r/'meta.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    return out
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
