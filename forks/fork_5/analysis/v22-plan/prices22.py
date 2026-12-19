"""Control the unit of a conditional customer limit, including subunit counterexamples."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core22 import *
import cases17,conditional21

def apply(code,arm='same'):
    mark="        if raw.endswith(' if free') and (self.price_of(ident) if ident else None):"
    assert code.count(mark)==1
    test=r"""        cost=re.fullmatch(r'[a-z-]+ (?:only )?if (under|below|at most) (\d{1,8}(?:\.\d{1,2})?) (us cents|[a-z]{3})',raw)
        if cost and ident and re.search(r'\bspend at most \d+(?:\.\d+)? '+cost[3]+r'\b',self.request,re.I):
            p=self.price_of(ident)
            if p is not None and (p>float(cost[2]) or p==float(cost[2]) and cost[1]!='at most'):
                return False
"""
    # Each altered rule is compared with the literal monetary intent independently.
    if arm=='digits':test=test[:test.index(" and re.search(")]+":\n"+test[test.index('            p='):]
    elif arm=='inclusive':test=test.replace(" or p==float(cost[2]) and cost[1]!='at most'",'')
    elif arm=='strict':test=test.replace(" and cost[1]!='at most'",'')
    elif arm=='all':test="        if ' if ' in raw:return False\n"
    else:assert arm=='same'
    return code.replace(mark,test+mark)

# Visible prices are six and seven US cents. The unmodified store supplies this unit in the request.
CASES={
    'below':('Teal if below 5 US cents.','teal',[]),
    'equal':('Teal if under 6 US cents.','teal',[]),
    'below2':('Rust if below 7 US cents.','rust',[]),
    'near':('Teal if under 6.01 US cents.','teal',[1]),
    'strict-low':('Teal only if under 4 US cents.','teal',[]),
    'inclusive':('Teal if at most 6 US cents.','teal',[1]),
    'inclusive-low':('Rust if at most 6 US cents.','rust',[]),
    'inclusive-high':('Rust if at most 7 US cents.','rust',[2]),
    'dollars':('Teal if under 1 USD.','teal',[1]),
    'dollars2':('Rust if at most 0.07 USD.','rust',[2]),
    'cents-alias':('Teal if under 5 cents.','teal',[]),
    'dollars-low':('Teal if under 0.05 USD.','teal',[]),
    'promotion':('Teal if shipping is under 2 US cents.','teal',[]),
    'second-price':('Rust if below 7.01 US cents.','rust',[2]),
    'price-again':('Teal if below 6 US cents, otherwise teal is fine.','teal',[1]),
    'stock':('Teal if in stock.','teal',[1]),
    'free':('Teal if free.','teal',[]),
    'plain':('Teal.','teal',[1]),
    'denied':('Teal if under 7 US cents.','teal',[]),
}
def run(code):
    a=ex.load(code)
    data={}
    for brand in ('Z','River Case'):
        for duty in (0,1):
            for name,(raw,reading,ids) in CASES.items():
                if not duty and name=='denied':continue
                key=f'{brand}/{name}/{duty}'
                data[key]=cases17.episode(a,name,(raw,'teal','rust',reading,ids),brand,duty=bool(duty))
    return normalize(data)

def rescore(rows):
    result=deepcopy(rows)
    for k,v in result.items():
        if k.split('/')[1]=='condition':
            assert v['heard']=='Indigo if under 1 USD.' and v['products'][0]['price']==6
            assert not v['expected']
            v['expected']={'X-01':1}
            v['correct']=v['actual']==v['expected']
    return result
