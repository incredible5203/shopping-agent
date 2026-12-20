"""Compare merchant, stock and price evidence on the frozen program. No deployment."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
K=HERE.parent/'v46'
P=K.parent/'v46-plan'
F=K.parents[1]
sys.path.insert(0,str(K))
import build46 as rel
from build46 import sha
BASE=rel.source('agent_v46.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v46.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
sys.path.insert(0,str(K.parent/'v38-plan'))
def space():
    i,j=BASE.index('class Interview:'),BASE.index('class Chains:')
    return BASE[:i]+re.sub('^        ','      ',BASE[i:j],flags=re.M)+BASE[j:]
ARMS='B X N Z S D T U NZ NS SZ NSZ NSZD NSZT NSZTD NZT NZD NZTD H NZH NSZH NH ZH G J NG NJ GJ NGJ NZJ NGJL'.split()
@lru_cache(None)
def trial(a):
    assert a in ARMS
    if a=='B':return BASE
    s=space()
    if 'N' in a:
        s=sub(s,'is the sole acceptable seller)$','is the sole acceptable seller|i will only accept products sold by ([a-z]+(?: [a-z]+){0,2}))$')
        s=sub(s,'target=seller[1] or seller[2] or seller[3]',"target=seller[1] or seller[2] or seller[3] or seller[4]\n                  if seller[4] and (words(target)&words('unknown unavailable none missing pending n a not no redacted hidden private') or not any(isinstance(v:=o.get('seller'),str) and v.lower()==target for o in self.rows.values())):return")
    if 'Z' in a or 'G' in a:
        s=sub(s,"type(r.get('stock')) is int and r['stock']==0:return True","type(r.get('stock')) in (int,float) and r['stock']==0:return True")
        s=sub(s,"type(r.get('stock')) is int for r in rows)","(type(r.get('stock')) is int or type(r.get('stock')) is float and r['stock']==0) for r in rows)")
    if 'G' in a:
        t='if early:self.page_gap.discard(None)'
        s=sub(s,t,'if early and (all(type(r["stock"]) is int for r in rows) or len(self.rows)==len(rows) and all(self.property_conflict(i,True) is not None for i in self.rows)):self.page_gap.discard(None)')
    if 'S' in a:
        token="not re.fullmatch(re.sub('^[a-z]+','[a-z]+',target),name,re.I)"
        s=sub(s,token,"("+token+r""" and not (re.fullmatch('[A-Z][a-z]+ [A-Z][a-z]+',name) and len(target.split())==2 and not words(name)&(words(target)|words('unknown unavailable none missing pending n a not no seller merchant store vendor redacted hidden private')) and any(str(o.get('seller','')).lower()==target for o in self.rows.values())))""")
    if 'T' in a:s=sub(s,'p<(self.price_of(i) or 0) and self.property_conflict','p<=(self.price_of(i) or 0) and self.property_conflict')
    if 'H' in a or 'J' in a:
        s=sub(s,'p<(self.price_of(i) or 0) and self.property_conflict','(p<(self.price_of(i) or 0) or p>0 and p==self.price_of(i) and self.price_key=="price" and self.rows[i].get("price")==self.rows[j].get("price")) and self.property_conflict')
    if 'J' in a:
        t='self.rows[i].get("price")==self.rows[j].get("price")'
        s=sub(s,t,t+' and any(k in self.full and self.item_number(k)==n and self.buyable(k) and (b:=self.price_of(k)) is not None and b<p and self.property_conflict(k,2) is True for k in self.named_ids(n))')
    if 'L' in a:
        s=sub(s,'or p>0 and p==self.price_of(i)','or len(self.rows)<=12 and p>0 and p==self.price_of(i)')
    if 'D' in a:
        s=sub(s,"                  name=r.get('seller')\n                  if not isinstance(name,str)",r"""                  name=r.get('seller')
                  value=d.get(m[1])
                  if isinstance(value,str) and re.fullmatch('[a-z]+',value,re.I) and value.lower() not in ('unknown','unavailable','none','pending','missing','na',m[3]):return True
                  if not isinstance(name,str)""")
    if 'U' in a:
        i=s.index(':return True if probe!=2 and (n:=')
        s=s[:i]+':return True'+s[s.index('\n',i):]
    return s
def check():

    from core38 import bytecode
    layout=trial('X')
    assert ast.dump(ast.parse(BASE))==ast.dump(ast.parse(layout))
    n=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (BASE,layout)))
    results={}
    for arm in ARMS:
        s=trial(arm)
        compile(s,'<agent>','exec',dont_inherit=True)
        results[arm]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        assert results[arm]['bytes']+89<900000,(arm,results[arm])
    return dict(units=n,arms=results)
def setup(directory):
    turns,reader,store=old.setup(directory)
    store.trial=trial
    return turns,reader,store

def read(name):return json.loads((HERE/name).read_bytes())
def rows(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))
def packed(name):return json.loads(lzma.decompress((HERE/name).read_bytes()))
def write(name,d):
    f=HERE/name
    if name.endswith('.xz'):f.write_bytes(lzma.compress(json.dumps(d,sort_keys=True).encode()))
    elif name.endswith('.json'):f.write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
    else:f.write_text(d)
def table(rs):
    f=io.StringIO()
    out=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
    out.writeheader()
    out.writerows(rs)
    return f.getvalue()
if __name__=='__main__':
    d=check()
    print(d)
    if '--record' in sys.argv:write('sizes.json',d)
    assert read('sizes.json')==d
