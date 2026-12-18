"""Use the old strict comparisons without updating their expected outcomes."""
from pathlib import Path
import sys, traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from refine14 import *
import price14
FINAL='PSQIDEAJ'
def control():
    reg,cross,special=prev.references()
    ref={**reg[prev.FINAL],**special,'crossed':cross[prev.FINAL]}
    saved=read('../v13/behavior.json')
    prev.rebind(ref,{**saved['history'],'tail':saved['tail']})
    ref['exclusions']=special['exclusions']['guarded']['cases']
    return ref
def one(key):
    code=variant(FINAL)
    try:
        if key=='exclusions':return key,exclusion13.panel(code)
        with patch.object(prev,'source',lambda _:code):
            return prev.run_one(('memory',key))
    except AssertionError as e:
        tb=traceback.extract_tb(e.__traceback__)[-1]
        print('UNMATCHED',key,tb.name,tb.lineno,str(e)[:150],flush=True)
        return key,dict(unmatched=True,file=Path(tb.filename).name,line=tb.lineno,fn=tb.name,reason=str(e)[:300])
def run():
    keys=list(control())
    order=['restored','study','panel','tail','crossed','earlier','stores','read']
    keys.sort(key=lambda k:order.index(k) if k in order else len(order))
    with ProcessPoolExecutor(max_workers=5) as pool:
        return normalize(dict(pool.map(one,keys)))
def paired():
    tests={k:[FINAL] for k in (*price14.PILOT,'history')}
    tests['history'].append('v13')
    with patch.object(price14,'variant',variant):return price14.run(tests,workers=4)
if __name__=='__main__':
    assert __debug__
    pin()
    if 'paired' in sys.argv:write('paired.json.xz',paired())
    else:write('regress.json.xz',run())
