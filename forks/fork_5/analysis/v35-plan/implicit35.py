"""Additional independent descriptions that need no modal or command verb."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import additional35 as extra
from trial35 import *

RULES={'origin':('Local production is compulsory.','origin','local','imported'),
       'certified':('Certified goods, please.','certification','certified','pending'),
       'seller':('North is the sole acceptable supplier.','seller','North','West'),
       'extra':('Red labels are mandatory.','label','red','blue')}

def run(arm,short):
    a=fresh(variant(arm))
    d={}
    for group in ('detail','padded'):
        for rule in (*RULES,'simple'):
            for mode in ('open','yes','no'):
                for pos in ('early','late'):
                    for n,policy in ([(4,'revise'),(12,'rigid')] if short else [(12,'revise'),(12,'late8')]):
                        for sh in ('one','pair'):
                            k=f'{group}/{rule}/{mode}/{n}/{sh}/{policy}'
                            if rule=='simple':
                                obj=stores35.Market(a,f'{group}/{mode}/0/{n}/{sh}/{policy}')
                            else:
                                with patch.object(extra,'RULES',RULES):
                                    obj=extra.Compound(a,k)
                            q=obj.view['query']
                            if pos=='early' and rule!='simple':
                                text=RULES[rule][0]
                                q=q.replace(text+' ','').replace('My total',text+' My total')
                            if pos=='early' or rule=='simple':
                                q=q.replace('Buy one of the cheapest in each of these sections.', 'Please get the cheapest one per category.' if pos=='early' else 'Buy the least expensive item per section.')
                            obj.view['query']=q
                            obj.input_before=sha(encode(normalize([obj.view,obj.brief])).encode())
                            with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'retry35',k)
                            if rule!='simple':assert q.count(RULES[rule][0])==1 and obj.groups[0][0]['sku'] not in r['target_cart']
                            d[k+'/'+pos]=r
    return d

def record(arm):
    short='--short' in sys.argv
    name='short' if short else 'implicit'
    d=normalize(run(arm,short))
    check(f'cross/{name}-{arm}.json.xz',d,'--record' in sys.argv)
    return arm,len(d),Counter(v['result'] for v in d.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for report in pool.map(record,[a for a in sys.argv[1:] if not a.startswith('--')]):print(*report,flush=True)
