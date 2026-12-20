"""Cross two agent_main episodes and compare the actual question-planning input."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial36 import *

LEFT='woven'
RIGHT='specially treated for water resistance and outdoor use'
TEXT=LEFT+', '+RIGHT

def before(a,other):
    class Supplier(stores36.Market):
        def __init__(self,a,k):
            super().__init__(a,k)
            for item in sum(self.groups,[]):
                item['detail'].update(weave=LEFT,WEAVE='unrelated' if other else RIGHT)
    with patch.object(stores34,'Market',Supplier):
        return stores34.one(a,'sources36','store/open/0/4/one/revise')

def shopper(a,mode):
    shop=stores8.Shop(a,mode)
    for r in shop.view['opening']['results']:r['attributes']['weave']=TEXT
    table=[]
    plans=[]
    key=a.Loom.key_table
    prompt=a.Loom.plan_prompt
    def hear(self):
        value=key(self)
        table.append(deepcopy(value))
        return value
    def ask(self,*args,**kw):
        value=prompt(self,*args,**kw)
        plans.append(value)
        return value
    with patch.object(a.Loom,'key_table',hear),patch.object(a.Loom,'plan_prompt',ask):
        row=stores8.w.run(a,mode,factory=lambda *_:shop)
    assert table and plans and len(row['terminal'])==1 and row['paid']<=48855
    return dict(observed=table,plans=plans,record=row)

def run(code):
    out={}
    for mode in ('question','named','unrelated'):
        a=fresh(code)
        initial=shopper(a,mode)
        b1=before(a,True)
        unrelated=shopper(a,mode)
        assert initial==unrelated
        b2=before(a,False)
        after=shopper(a,mode)
        repeated=shopper(a,mode)
        assert after==repeated
        assert initial==shopper(fresh(code),mode)
        out[mode]=dict(initial=initial,unrelated=unrelated,after=after,repeat=repeated,first=[b1,b2])
    return out

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    if '--pilot' not in sys.argv:pinned()
    for arm in sys.argv[1:]:
        if arm.startswith('--'):continue
        d=normalize(run(variant(arm)))
        if '--pilot' not in sys.argv:check(f'cross/influence-{arm}.json.xz',d,'--record' in sys.argv)
        for k,r in d.items():
            first,last=r['initial'],r['after']
            print(arm,k,[f for f in first if first[f]!=last[f]],
                  [f for f in first['record'] if first['record'][f]!=last['record'][f]],flush=True)
