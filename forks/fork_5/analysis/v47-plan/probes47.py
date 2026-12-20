"""Count actual conflict checks under dense ties. Stub catalog lookups only. No timing inference."""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market47 import *
def measure(mod,a,n,style):
    seen=Counter()
    def traced(name,fn):
        def run(*args):
            seen[name]+=1
            return fn(*args)
        return run
    rows={}
    for i in range(n):
        r=dict(price=10,stock=1,detail=dict(weave='plain'))
        if i==n-1:r['seller']='Silver'
        if i==0 and style!='same':r.update(price=2,seller='Sable' if style!='eligible' else 'Silver')
        if style=='split' and i not in (0,n-1):r['price']=11+i
        if style=='all known' and i not in (0,n-1):r['seller']='Sable'
        rows[str(i)]=r
    ids=tuple(rows)
    o=SimpleNamespace(items=[SimpleNamespace(qty=1)],msg_used=0,bound=False,field_terms={},ranked=False,price_key='price',
        request='Buy one. Choose only products from the Silver store. The weave must be exactly plain.',
        brief={},rows=rows,full=rows)
    o.price_of=traced('price',lambda i:rows[i]['price'])
    o.item_number=traced('line',lambda i:1)
    o.named_ids=traced('ids',lambda i:ids)
    o.buyable=traced('stock',lambda i:True)
    o.states_needs=traced('fit',lambda i,j:True)
    o.property_conflict=traced('check',lambda *args:mod.Loom.property_conflict(o,*args))
    ranked=all(o.property_conflict(i,True) is not None for i in ids)
    assert ranked==(style in ('split','all known','eligible') or style=='lower' and (a=='NGJ' or a=='NGJL' and n<=12) or style in ('lower','same') and a=='NZH'),(style,a,seen,ranked)
    return dict(arm=a,style=style,rows=n,resolved=int(ranked),**{k:seen[k] for k in ('check','ids','line','price','stock','fit')})
def study():
    output=[]
    for a in ('B','NZH','NGJ','NGJL'):
        mod=driver.fresh(trial(a))
        for n in (6,12,13,24,48):
            for style in ('lower','same','split','all known','eligible'):
                output.append(measure(mod,a,n,style))
    return table(output)
if __name__=='__main__':
    text=study()
    if '--record' in sys.argv:write('probes.csv',text)
    assert text==(HERE/'probes.csv').read_text()
