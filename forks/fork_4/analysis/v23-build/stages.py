"""Verify the approved build sequence against all four independent fixtures."""
from pathlib import Path
import sys,json
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent23 as checks
from independent23 import b,v,p,api

def run(name):
    result={}
    controls=v.c.read(b.HERE/'out'/('new-'+name+'.json'))
    before,final=[controls[k]['rows'] for k in ('base','source')]
    for code in ('NSEL','CNSEL','CNSELY','CNSELYFHIK',b.plan.ARM):
        path=v.write(code,b.LAB)
        a=(p.x.d.f.load if name=='prices' else api['load'])(path)
        rows=json.loads(json.dumps(getattr(checks,name)(a)))
        assert rows.keys()==before.keys()
        def admitted(k):
            if name=='prices':return 'C' in code or not k.startswith('foreign/')
            return dict(items='K',consent='Y',offers='T')[name] in code
        expected={k:final[k] if admitted(k) else before[k] for k in before}
        delta=[k for k in rows if rows[k]!=expected[k]]
        if delta:
            print(code,name,delta[:4],file=sys.stderr)
            for k in delta[:1]:
                print({key:(r,expected[k][key]) for key,r in rows[k].items() if r!=expected[k][key]},file=sys.stderr)
        assert not delta
        result[code]=dict(**v.c.info(path.read_text()),totals=p.compare(rows,before)['totals'],
            digest=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
