"""Compare property exclusions and optional merchant clauses on the frozen program. No deployment."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
R=HERE.parent/'v47'
G=R.parent/'v47-plan'
F=R.parents[1]
sys.path.insert(0,str(R))
import build47 as rel
from build47 import sha
BASE=rel.source('agent_v47.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v47.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
sys.path.insert(0,str(R.parent/'v38-plan'))
sys.path.insert(0,str(G))
ARMS='B R E C RE REC P S W Q D A T PS PSC PD PC F U M H I V HF IF MF VF K HK KF HKF HKU Y O YO HKFYO Z'.split()
@lru_cache(None)
def trial(a):
    assert a in ARMS
    s=BASE
    if 'P' in a or 'W' in a or 'Q' in a:
        t='      wide=(probe or self.ranked) and words(prefix'
        optional=r"""      if not seller and (probe or self.ranked) and (soft:=re.search('[.] i would prefer (?:([a-z]+(?: [a-z]+){0,2}) as my seller|products sold by ([a-z]+(?: [a-z]+){0,2}))$',prefix.lower())):
          name=soft[1] or soft[2]
          if not words(name)&words('unknown unavailable none missing pending n a not no redacted hidden private only and or except') and any(isinstance(v:=o.get('seller'),str) and v.lower()==name for o in self.rows.values()):prefix=prefix[:soft.start()]
"""
        if 'W' in a:optional="      if not seller and re.search(r'\\b(?:prefer|supplier|sold by)\\b',prefix,re.I):prefix=prefix.rsplit('. ',1)[0]\n"
        if 'Q' in a:optional=optional.replace('i would prefer (?:','(?:i would prefer (?:').replace("))$',prefix", "))|i will only accept products sold by ([a-z ]+) if possible)$',prefix").replace(' or soft[2]',' or soft[2] or soft[3]')
        s=sub(s,t,optional+t)
    if 'S' in a:
        s=sub(s,"                  name=r.get('seller')",r"""                  name=r.get('seller')
                  value=d.get(m[1])
                  if isinstance(value,str) and re.fullmatch('[a-z]+',value,re.I) and value.lower() not in ('unknown','unavailable','none','pending','missing','na',m[3]):return True""")
    if 'D' in a:
        s=sub(s,"                  name=r.get('seller')",r"""                  name=r.get('seller')
                  value=d.get(m[1])
                  if isinstance(value,str) and re.fullmatch('[a-z]+',value,re.I) and value.lower() not in ('unknown','unavailable','none','pending','missing','na',m[3]) and any(self.item_number(i)==self.item_number(j)!=0 and self.property_conflict(j,2) is False for j in self.named_ids(self.item_number(i)) if probe!=2 and j in self.full):return True""")
    if 'A' in a:
        s=sub(s,'is the sole acceptable seller)$','is the sole acceptable (?:seller|supplier))$') if 'is the sole acceptable seller)$' in s else sub(s,'is the sole acceptable seller|i will','is the sole acceptable (?:seller|supplier)|i will')
    if 'T' in a:
        s=sub(s,"type(r.get('stock')) is float and r['stock']==0","type(r.get('stock')) is float and r['stock'].is_integer() and r['stock']>=0")
    if 'R' in a:
        s=sub(s,'if self.ranked:fits=[i for i in fits if not self.property_conflict(i)]','fits=[i for i in fits if not self.property_conflict(i,True)]')
    if 'E' in a:s=sub(s,'i not in self.suggested_edits) and self.property_conflict(i):','i not in self.suggested_edits) and self.property_conflict(i,True):')
    if 'C' in a:s=sub(s,'any(self.property_conflict(i) for i in view[0])','any(self.property_conflict(i,True) for i in view[0])')
    if 'F' in a or 'U' in a:
        s=sub(s,"type(r.get('stock')) in (int,float) and r['stock']==0:return True","(r.get('stock') is False or type(r.get('stock')) in (int,float) and r['stock']==0):return True")
        t="(type(r.get('stock')) is int or type(r.get('stock')) is float and r['stock']==0)"
        s=sub(s,t,"(r.get('stock') is False or "+t+")")
    if 'U' in a:
        s=sub(s,'if early and (all(type(r["stock"]) is int for r in rows)','if early and (all(type(r["stock"]) is int or r["stock"] is False for r in rows)')
    if 'M' in a:
        s=sub(s,'|i will only accept products sold by ([a-z]+','|(?:i will only accept products sold by|only (?:products|items) sold by|please (?:buy|choose) only (?:products|items) sold by|both items must be sold by|the seller must be) ([a-z]+')
    if 'H' in a:
        s=sub(s,'|i will only accept products sold by ([a-z]+','|(?:i will only accept products sold by|please (?:buy|choose) only (?:products|items) sold by) ([a-z]+')
    if 'I' in a:
        s=sub(s,'|i will only accept products sold by ([a-z]+','|(?:i will only accept products sold by|please (?:buy|choose) only (?:products|items) sold by|only (?:products|items) sold by) ([a-z]+')
    if 'K' in a:
        s=sub(s,'([a-z]+(?: [a-z]+){0,2}))$', '([a-z]+(?: [a-z]+){0,2})|only (?:products|items) sold by ([a-z]+(?: [a-z]+){0,2}) are acceptable)$')
        s=sub(s,'or seller[3] or seller[4]','or seller[3] or seller[4] or seller[5]')
        s=sub(s,'if seller[4] and (words(target)','if (seller[4] or seller[5]) and (words(target)')
    if 'V' in a:
        s=sub(s,'i not in self.suggested_edits) and self.property_conflict(i):',"""i not in self.suggested_edits) and (self.property_conflict(i) or not self.ranked and not self.page_gap and 1<=len(self.rows)<=12 and self.property_conflict(i,2) is True and all(j in self.full and self.property_conflict(j,2) is not None for j in self.named_ids(self.item_number(i)))):""")
    if 'Y' in a:
        t='check with me before charging (?:the|my) card[.!]?'
        s=sub(s,t,'(?:check with me before charging (?:the|my) card|(?:get|obtain) my (?:permission|approval) before taking payment|ask me before you charge me)[.!]?')
    if 'O' in a:
        s=sub(s,'|after|cancel|forget|question)','|after|cancel|call off|forget|question)')
        s=sub(s,'(?:cancel (?:this|the|my) (?:order|purchase)|forget','(?:(?:i want to )?(?:cancel|call off) (?:this|the|my) (?:order|purchase)|forget')
    if 'Z' in a:
        s=sub(s,'|after|cancel|forget|question)','|after|cancel|call off|forget|question)')
        t="            phrase=' '.join(said.split())"
        s=sub(s,t,t+"""
            if re.search(r'\\b(?:cancel|call off)\\b',phrase,re.I):phrase='Cancel my order.'
            if re.search(r'\\bbefore\\b.*\\b(?:payment|charge|charging)\\b',phrase,re.I):phrase='Ask me before paying.'""")
    return s
def check():
    results={}
    for arm in ARMS:
        s=trial(arm)
        compile(s,'<agent>','exec',dont_inherit=True)
        results[arm]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        assert results[arm]['bytes']+89<900000,(arm,results[arm])
    return results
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
