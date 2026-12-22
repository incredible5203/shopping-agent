"""Isolate count recovery from field-name expansion. Inspect the active request state after read_items."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
X=runpy.run_path(str(K/'measure-Codex.py'))
M,E=X['M'],X['E']
def build(path,q):
    b=path.read_bytes()
    assert E['sha'](b)==T['PIN']
    s=b.decode()
    def qty(s):
        mark='        self.items_of_brief(brief)\n'
        return T['once'](s,mark,mark+r"""        if self.one()and(m:=self.items[0]).qty==1 and _f('[a-z]+',m.name,_i)and(h:=_f(r'(?:please )?(?:buy|get|order) ([a-z]+) '+m.name+r's\.?',self.request.strip(),_i)):
            m.qty=GROUND_NUMBERS.get(h[1].lower(),1)
""")
    def multi(s):return T['once'](s,r"([a-z]+)(?:: ([\w-]+)|",r"([a-z]+(?: [a-z]+)?)(?:: ([\w-]+)|")
    authorized=T['once'](qty(s),r"m.name+r's\.?',self.request.strip()",r"m.name+r's(?:\. wait for my approval)?\.?',self.request.strip()")
    clause=T['once'](qty(s),r"m.name+r's\.?',self.request.strip()",r"m.name+'s(?:'+SIGN_STEP+')?',self.request.strip().removesuffix('.')")
    return T['T']['T']['write'](q,dict(base=s,count=qty(s),multi=multi(s),joined=multi(qty(s)),suffix=authorized,clause=clause))
def cases():
    for name,prefix,(word,count),suffix in product(('jar','roller','cable','gasket'),('Buy','Please order','Get'),
          [('three',3),('eleven',11),('two',2),('four',4)],('.','')):
        yield f'count/{name}/{prefix}/{word}/{suffix}',f'{prefix} {word} {name}s{suffix}',name,1,[],count,[]
    for name,phrase in product(('jar','gasket','lamp'),('base type','surface finish','handle color','casing grade')):
        yield 'field/'+name+'/'+phrase,f'Buy a {name} with {phrase}: matte.',name,1,[],1,[(1,phrase+': matte')]
    for name,phrase in product(('jar','gasket','lamp'),('gift note','delivery address','payment method','order label','shipping method','contact name')):
        yield 'other/'+name+'/'+phrase,f'Buy a {name} with {phrase}: Indigo.',name,1,[],1,[]
    for name,(pattern,v)in product(('jar','gasket','lamp'),[('Buy three {n}s only if they fit.',1),('Do not buy three {n}s.',1),('The sign reads "Buy three {n}s."',1),('Buy blue {n}s.',1),('Buy two {n}s and a box.',1),('Buy a pack of three {n}s.',1),('Ask before you buy three {n}s.',1),('Buy 3 x {n}.',3)]):
        yield 'guard/'+name+'/'+pattern,pattern.format(n=name),name,1,[],v,[]
    for name in ('jar','gasket','lamp'):
        yield 'prior/'+name,f'Buy three {name}s.',name,2,[],3,[]
        yield 'already/'+name,f'Buy three {name}s.',name,3,[],3,[]
        yield 'explicit/'+name,f'Buy a {name} with color: blue.',name,1,['color: red'],1,[(1,'color: blue')]
def main(path,q,z):
    meta=build(path,q)
    rows={};by={}
    for arm in meta:
        m=M['load'](q,arm)
        r=rows[arm]={}
        stats=by[arm]={}
        for key,text,n,qty,must,expected,want in cases():
            s=M['shop'](m,text)
            s.brief=dict(items=[dict(name=n,shelf=n+'s',quantity=qty,musts=list(must))])
            s.read_items(s.brief)
            r[key]=dict(text=text,brief=s.brief,qty=s.items[0].qty,needs=s.needs_now(),expected=[expected,want],
                         correct=s.items[0].qty==expected and s.needs_now()==want)
        for tag,text,ok,needs,quantities in M['blind'](m):r['blind/'+tag]=dict(text=text,qty=quantities,needs=needs,correct=ok)
        for key,v in r.items():
            ref=rows['base'][key]['correct']
            for name in ('all',key.split('/')[0]):
                stats.setdefault(name,Counter()).update(n=1,correct=int(v['correct']),lost=int(ref and not v['correct']),gain=int(not ref and v['correct']))
        print(arm,stats['all'],stats['blind'],flush=True)
    E['save'](z,'intent',rows,dict(by=by,programs=meta))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
