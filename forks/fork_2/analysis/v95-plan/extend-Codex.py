"""Independent extensions to the first combined trial and fresh, interacting approval boundaries."""
from pathlib import Path
from functools import lru_cache
from multiprocessing import get_context
from itertools import product
from collections import Counter
import json,lzma,runpy,sys
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'turns-Codex.py'))
M,K,G,pack,sha=[X[k]for k in ('M','K','G','pack','sha')]
T=M['T']
arms=['combined','sign','strict','consent','revised']
@lru_cache(None)
def build(a):
    assert a in arms
    src=T['build']('combined')
    edits=[]
    if a in ('sign','revised'):
        edits.append(("in entries and self.request_scope()=='hold':banned.append","in entries and self.request_scope(opening=single)=='hold':banned.append"))
    if a in ('consent','revised'):
        edits.append(("pause=full(r'please wait(?: for my (?:approval|permission))?","pause=full(r'please wait(?: for my (?:approval|permission|consent))?"))
    if a in ('strict','revised'):
        edits.extend([
          ("s=s.replace('pay','check out',1)","s=s.replace('pay','check out',1)\n            if opening and _full(r'do not check out if the (cost|total) is at least [0-9]{1,9} us cents',s):continue"),
          ("cents',p)for p in entries if plan","cents',p)or single and banned and _full(r'do not (?:check out|pay) if the (?:total|cost) is at least ([0-9]{1,9}) (us )cents',p)for p in entries if plan"),
          ("self.pay_term=min(int(t[1])for t in terms),False","self.pay_term=min(((int(t[1]),' is at least 'in t[0])for t in terms),key=lambda x:(x[0],not x[1]))")])
    for old,new in edits:
        assert src.count(old)==1 and new not in src,old
        src=src.replace(old,new)
    revert=src
    for old,new in reversed(edits):revert=revert.replace(new,old)
    assert revert==T['build']('combined')
    assert len(src.encode())<900000
    compile(src,'trial.py','exec')
    return src
def extra():
    out={}
    for k,c in K['S']['cases']().items():
        if c['verb']!='pay'or not c['part']or c['gap']!=0 or c['answer']!='yes'or c['sparse']!=(c['ending']=='split'):continue
        due=c['due']
        assert due==sum(n*K['N']['stock'][i][2]for i,n in c['target'].items())+c['postage']
        for author,verb,(criterion,tests)in product(('Wait for my permission','I need to sign off before you pay'),('pay','check out'),[
            ('zero',[(0,True)]),('tie-left',[(due,True),(due,False)]),('tie-right',[(due,False),(due,True)]),
            ('open',[(due+1,True),(due,False)]),('inside',[(due+1,True)]),('less',[(due-1,False),(due+3,True)]),
            ('equal',[(due,False)]),('exact',[(due,True)])]):
            expected=c['expected'].copy()
            if any(due>=t if strict else due>t for t,strict in tests):expected.update(receipt={},end='refuse',checkouts=0,paid=0)
            clauses=' '.join('Do not '+verb+' if the total '+('is at least'if strict else'exceeds')+f' {t} US cents.'for t,strict in tests)
            request=c['request'].split('. ')[0]+'. '+author+'. Prepare my basket. '+clauses
            key='/'.join([criterion,author,verb,k.split('/',4)[4]])
            assert key not in out
            out[key]=dict(c,request=request,script=criterion,expected=expected,verb=verb)
    assert len(out)==1024
    return out
def panel(n):
    if n=='interaction':return K['S']['visit'],extra()
    if n=='turns':return X['visitor'](),X['cards']()
    if n=='loop-ties':
        cs={k:c for k,c in extra().items()if c['route']=='direct'and c['mode']=='movement'}
        return X['visitor'](),cs
    return K['panel'](n)[:2]
def jobs(n):
    if n in ('replies','nursery','between','conditions'):return ['base94','combined','consent','revised']
    if n in ('interaction','loop-ties','turns','ceilings','scheduled'):return ['base94','combined','sign','strict','revised']
    return ['revised']
def execute(job):
    q,n,a=job
    m,cs=panel(n)
    path=q/'arms'/(a+'.py')
    assert path.read_text()==(T['base']if a=='base94'else build(a))
    pair=K['N']['H']['FIX']['load'](str(path))
    rows={k:M['visit'](m,pair,c)for k,c in cs.items()}
    for k in sorted(cs)[::-103]:assert rows[k]==M['visit'](m,pair,cs[k])
    (q/('ext-'+n+'-'+a+'.xz')).write_bytes(lzma.compress(pack(rows),preset=1))
    print(n,a,len(rows),flush=True)
def base(n):
    if n=='turns':return G['unpack'](J/'turns-Codex.json.xz')['base94']
    if n in ('interaction','loop-ties'):return None
    if n in ('ceilings','replies'):return G['unpack'](J/'outcomes-Codex.json.xz')[n]['base94']
    return K['panel'](n)[2]
def collate(q,panels,writing):
    f=J/'extensions-Codex.json.xz'
    archive={}if writing else G['unpack'](f)
    scores={}
    for n in panels:
        m,cs=panel(n)
        b=base(n)
        if writing:
            rows={a:G['unpack'](q/('ext-'+n+'-'+a+'.xz'))for a in jobs(n)}
            if b is None:b=rows['base94']
            if 'base94'in rows:assert rows['base94']==b
            assert all(v.keys()==cs.keys()for v in rows.values())
            archive[n]={a:{k:v for k,v in values.items()if v!=b[k]}for a,values in rows.items()if a!='base94'}
            if n in ('interaction','loop-ties'):archive[n]['base94']=b
        elif b is None:b=archive[n]['base94']
        assert b.keys()==cs.keys()
        scores[n]=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),arms={})
        for a in dict.fromkeys(['base94']+jobs(n)):
            allstats=scores[n]['arms'][a]={}
            for k,c in cs.items():
                r=archive[n].get(a,{}).get(k,b[k])
                z=G['count'](c,b[k],r)
                if n in ('turns','loop-ties'):
                    z.update(closed=int(r['opening']['closed']),deferred=int(not r['opening']['closed']))
                    assert len(r['opening']['proposals'])==1
                for tag in ('all','script/'+c['script'],'shape/'+str(c.get('shape','other')),c['route']):
                    allstats.setdefault(tag,Counter()).update(z)
        print(n,[(a,x['all']['correct'],x['all']['lost'],x['all']['new'])for a,x in scores[n]['arms'].items()],flush=True)
    if writing:f.write_bytes(lzma.compress(pack(archive),preset=3))
    record=dict(archive=sha(f.read_bytes()),sources={a:T['meta'](build(a))for a in arms},results=scores)
    if writing:f.with_suffix('').write_text(json.dumps(record,indent=1,sort_keys=True)+'\n')
    assert record==T['read'](f.with_suffix(''))
if __name__=='__main__':
    q=Path(sys.argv[1])
    panels=['interaction','loop-ties','turns','ceilings','replies','scheduled','nursery','between','conditions']+G['panels']
    if sys.argv[1]!='--check':
        for a in arms:
            src=build(a)
            print(a,T['meta'](src),flush=True)
            (q/'arms'/(a+'.py')).write_text(src)
        if '--score'not in sys.argv:
            todo=[(q,n,a)for n in panels for a in jobs(n)if not(q/('ext-'+n+'-'+a+'.xz')).exists()]
            with get_context('fork').Pool(8,maxtasksperchild=3)as pool:pool.map(execute,todo,chunksize=1)
    collate(q,panels,sys.argv[1]!='--check')
