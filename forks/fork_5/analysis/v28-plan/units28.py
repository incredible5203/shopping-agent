"""Change only the scripted budget unit and check the same stockout paths."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial28 import *

class Aligned(money28.Store):
    def __init__(self,a,k):
        super().__init__(a,k)
        assert self.brief['budget_unit']=='GBP' and '40 CAD.' in self.view['query']
        self.brief['budget_unit']='CAD'

def compare(arm):
    a=fresh(variant(arm))
    base=get(arm,'money28')
    result={}
    with patch.object(money28,'Store',Aligned):
        for k,r in base.items():
            if r['unit']!='CAD':continue
            row=normalize(money28.one(a,k))
            for n in ('expected','inventory','query','chosen','offers','net','inserted','excluded','fees','contacts'):
                assert row[n]==r[n],(k,n)
            b.decision.check_cart_result(row)
            if arm==FINAL:
                assert row['result']=='correct' and not set(row['actual']).intersection(row['excluded'])
                if r['result']=='miss':
                    assert set(r['checks'])=={'mixed currencies'} and r['cart']==row['actual']
            result[k]=row
    assert len(result)==12
    return result

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:compare(a) for a in ('v27',FINAL)}
    check('units.json.xz',data,'--record' in sys.argv)
    for k,r in data.items():print(k,Counter(v['result'] for v in r.values()))
