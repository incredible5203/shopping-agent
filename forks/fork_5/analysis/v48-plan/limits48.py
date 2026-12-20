"""Cross short history, stale coverage, hidden validity, mixed results and two numeric zero forms."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from new48 import *
def design():
    for t,mode,sh,f in itertools.product(('falseRival','falseHidden','falseAlias','falseAliasHidden','zeroAndFalse','partial','stale','mixed'),
                                          ('open','yes','no','cancel'),('one','pair'),(0,1)):
        yield t,mode,f,4,sh,'revise','double'
def limited(m,c):
    t,mode,f,n,sh,p,l=c
    if t not in ('partial','stale','mixed'):return play(m,c)
    key='/'.join(map(str,c[:-1]))
    with patch.object(st,'FAMILIES',FAMILIES),patch.object(st,'SELLERS',SELLERS),patch.object(st,'SPEC',SPEC):
        obj=st.Market(m,key)
    r=sum(obj.groups,[])[4]
    r['stock']=False
    obj.reset()
    with patch.object(st.stores34,'Market',lambda *_:obj):
        x=driver.normalize(st.stores34.one(m,'stock38',key))
    assert x['target_cart']==obj.ref and not (x['declined'] and x['actual'])
    return x
def test(a):
    m=driver.fresh(trial(a))
    return {case(c):limited(m,c) for c in design()}
if __name__=='__main__':
    d={}
    for a in ('B',FINAL,'HKU'):
        data=d[a]=test(a)
        print(a,Counter(x['result'] for x in data.values()),Counter(flag for k,v in data.items() for flag in pair('short',k,d['B'][k],v)['flags']),flush=True)
    write('short.json.xz',d)
