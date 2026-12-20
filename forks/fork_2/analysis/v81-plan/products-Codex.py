"""Private alternatives for recognizing a quantity only after product evidence is available."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J.parent/'v80-plan/basket-Codex.py'))
arms='counts spoken supported singles multiple joint'.split()
@lru_cache(None)
def source(arm):
    if arm=='v80':return T['base']
    assert arm in arms
    code=T['build'](T['flags']if arm=='joint'else 'local')
    key='            if quantity:\n                if any(type(line[k])is not int or line[k]!=held[ident]for k in quantity):'
    guard="not write and self.price_key=='amount'and 'amount'in line and 'item_count'in line"
    heard='all(i.told for i in self.items)'
    strict="(n:=self.line_items(list(held)).get(ident))and(terms:=[t for j,t in self.needs_now()if j==n])and all(self.need_holds(ident,t,True)for t in terms)"
    if arm=='spoken':guard+=' and '+heard
    elif arm=='supported':guard+=' and '+strict
    elif arm in ('singles','joint'):
        guard+=" and len(self.items)==len(held)==1 and(terms:=self.needs_now())and all(self.need_holds(ident,t,True)for _,t in terms)"
    elif arm=='multiple':guard+=' and '+heard+'and '+strict
    insert="            if "+guard+":quantity=[k for k in quantity if k!='amount']+['item_count']\n"
    code=T['one'](code,key,insert+key)
    compile(code,'alternative','exec')
    assert len(code.encode())<900000
    return code
def measure(ref,rows,arm):
    f=A['measure']
    old=f.__globals__['source']
    try:
        f.__globals__['source']=source
        d=f(ref,rows,arm)
        d['bytes']=len(source(arm).encode())
        return d
    finally:f.__globals__['source']=old
def run(q,arm):
    c=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
    p=q/f'arms/{arm}.py'
    if arm=='v80':assert p.read_text()==source(arm)
    else:p.write_text(source(arm))
    rows=A['index'](c['run'](arm))
    assert len(rows)==138
    (q/f'products-{arm}.json').write_text(json.dumps(rows,sort_keys=True))
    print(arm,sum(r['grade']for r in rows.values()),sum(r['final']['decision']=='order'and not r['grade']for r in rows.values()),flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1]).parent
    for arm in sys.argv[2:]:run(q,arm)
