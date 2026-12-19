"""Direct tests of the sold-out replacement suggestion. No action or order is inferred."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial26 import *

def inspect(code):
    a=fresh(code)
    class Review:
        sold_out=a.Loom.sold_out
        cart_ids=a.Loom.cart_ids
        take_fit=a.Loom.take_fit
        replacements=a.Loom.replacements
        swap_text=a.Loom.swap_text
        def judges(self):return [a.LIGHT]
        def swap_prompt(self,lost,records):
            self.shown=records
            return ''
        def ask(self,*args):return dict(fits=self.response)
        def left(self):return self.steps
    results={}
    for k in ('aligned','inverted','missing','unavailable','quantity','stale','different-unit','unknown-id','carted','withdrawn'):
        for steps in (2,25):
            for rev in (0,1):
                o=Review()
                o.scope,o.trace,o.gone,o.full=[],[],{},{}
                o.limits=a._Limits()
                o.steps=steps
                o.cart_view=None
                o.cart_lines={'lost':1}
                o.brief={'pick':'cheapest'}
                o.rows={i:dict(sku=i,price=price,currency='GBP',stock=3) for i,price in (('oak',3),('elm',7))}
                o.seen_order=list(o.rows)
                o.unavailable=set()
                o.response=[dict(id='oak',price=3),dict(id='elm',price=7)]
                best='oak'
                if k=='inverted':o.response=[dict(id='oak',price=11),dict(id='elm',price=2)]
                if k=='missing':o.response[0].pop('price')
                if k=='unavailable':o.unavailable.add('oak')
                if k=='quantity':o.rows['oak']['stock']=1
                if k=='stale':o.rows['oak']['stale']=True
                if k=='different-unit':o.rows['oak']['currency']='EUR'
                if k=='unknown-id':o.response.insert(0,dict(id='no-record',price=1))
                if k=='carted':o.cart_lines['oak']=1
                if k=='withdrawn':o.gone['oak']=3
                if k in ('unavailable','quantity','stale','different-unit','carted','withdrawn'):best='elm'
                if rev:o.response.reverse()
                picks=o.replacements(['lost'])
                assert picks and not o.scope and o.trace[-1]['kind']=='swap'
                hint=o.swap_text(['lost'],picks)
                assert picks[0] in hint
                available=[i for i in o.rows if i not in o.cart_lines and not o.sold_out(i)]
                raw=min(available,key=lambda i:o.rows[i]['price'])
                feasible=[i for i in available if o.rows[i]['currency']=='GBP' and not o.rows[i].get('stale') and o.rows[i]['stock']>=2]
                guarded=min(feasible,key=lambda i:o.rows[i]['price'])
                assert guarded==best
                results[f'{k}/{steps}/{rev}']=dict(steps=steps,qty=2,shown=o.shown,model=o.response,
                    suggestions=picks,first=picks[0],expected=best,raw=raw,guarded=guarded,
                    short=steps<=o.limits.swap_few,absent_from_prompt=picks[0] not in available)
    return results

def study():
    left=inspect(variant('v25'))
    right=inspect(variant(FINAL))
    assert left==right
    return dict(cases=left,correct={f:sum(v[f]==v['expected'] for v in left.values()) for f in ('first','raw','guarded')},
                omitted=sum(v['absent_from_prompt'] for v in left.values()))
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    data=study()
    check('suggestions.json',data,'--record' in sys.argv)
    print(len(data['cases']),data['correct'],data['omitted'])
