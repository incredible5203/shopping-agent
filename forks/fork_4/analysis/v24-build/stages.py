"""Reproduce the failed candidate, a loose correction and all safe stages."""
from pathlib import Path
import sys,json
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
import revision24 as rev
import independent24 as checks
from independent24 import b,v,p,api

def run(name):
    result={}
    for code in ('base','pilot','loose','C','CFLG','CFLTG'):
        if code=='loose' and name!='compounds':continue
        text=rev.revised(code) if code in ('pilot','loose') else rev.revised(arm=code)
        path=b.LAB/(code+'-'+name+'.py')
        path.write_text(text)
        a=(p.x.d.f.load if name=='prices' else api['load'])(path)
        rows=json.loads(json.dumps(getattr(checks,name)(a)))
        if code=='base':base=rows
        report=p.compare(rows,base)
        result[code]=dict(**v.c.info(text),totals=report['totals'],digest=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
        if code in ('pilot','loose') and name in ('items','compounds'):
            result[code]['changes']=report['changes']
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
