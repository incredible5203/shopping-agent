"""Resolve independent target, prior ceiling and short-assent failures in the second pass."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
once=T['once']
def targets(s):
    return once(s,r"i approve (only (the )?(?!.*\b(order|payment|purchase|checkout)\b)[\w -]+|[\w -]+, not the (order|purchase))[.!]?",
        r"i approve(\?| ((only )?(the )?(?!.*\b(order|payment|purchase|checkout|pay|authorize)\b)[\w-]+(\. ask again before paying)?|[\w -]+, not the (order|purchase))[.!]?)")
def short(s):
    return once(s,'src and au and lim and msg==YES and self.signed_order()', 'src and au and lim and self.signed_order()')
def limit(s):
    return once(s,r"and fm(r'yes,? go ahead|i approve(\. you may pay now| and authorize payment| the order)?',msg):self.pay_term=lim",
        r"and self.signed_order()and not _s(r'\b(waive|ignore|withdraw|lift|remove|instead)\b',msg):self.pay_term=lim")
def build(q,r):
    m=json.loads((q/'meta.json').read_text())
    def read(name):
        b=(q/'arms'/(name+'.py')).read_bytes()
        assert T['I']['sha'](b)==m[name]['sha256']
        return b.decode()
    s=read('combined')
    results=dict(base=read('base'),share=read('share'),first=s,short=short(s),target=targets(s),limit=limit(s),
            both=limit(short(s)),combined=targets(limit(short(s))))
    out={}
    (r/'arms').mkdir(parents=True,exist_ok=True)
    for name,v in results.items():
        data=v.encode()
        compile(data,name,'exec')
        out[name]=dict(bytes=len(data),room=899999-len(data),sha256=T['I']['sha'](data))
        print(name,len(data),flush=True)
        (r/'arms'/(name+'.py')).write_bytes(data)
    (r/'meta.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    return out
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
