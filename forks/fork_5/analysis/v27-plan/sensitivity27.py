"""Independent review of the stockout ranking study against alternative price contracts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial27 import *
import quotes27

def study(record):
    pinned()
    pairs={}
    for arm in ('v26','OVDSP',BASE,FINAL,'SP','SPH','Sq','p'):
        code=variant(arm)
        a=fresh(code)
        rows=quotes27.run(a)
        check('quotes/'+arm+'.json.xz',rows,record)
        pairs[arm]=dict(bytes=len(code.encode()),sha256=sha(code.encode()),scores=Counter(v['result'] for v in rows.values()))
        print(arm,pairs[arm],flush=True)
        if arm=='v26':base=rows
        else:
            assert all(all(v[x]==base[k][x] for x in ('inventory','query','input','expected','offers')) for k,v in rows.items())
            print(Counter((k.split('/')[0],base[k]['result'],v['result'])for k,v in rows.items() if base[k]['result']!=v['result']),flush=True)
    check('quotes.json',pairs,record)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    study('--record' in sys.argv)
