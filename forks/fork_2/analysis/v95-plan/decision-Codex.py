"""Test one shared, context-bound refusal predicate at the loop and the fallback. No installation."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
from itertools import zip_longest
from functools import lru_cache
import sys,json,runpy,lzma,ast
J=Path(__file__).resolve().parent
L=runpy.run_path(str(J/'finish-Codex.py'))
T,K,G,M,E,pack,sha=[L[k]for k in ('T','K','G','M','E','pack','sha')]
unpack=G['unpack']
panels=['interaction','loop-ties','turns','ceilings','scheduled','replies','nursery','conditions','between']+G['panels']
@lru_cache(None)
def build(a):
    assert a in ('base94','split','shared','bound95')
    if a=='base94':return T['base']
    raw=L['build']('settled95')if a=='bound95'else T['build']('compact')
    assert '_rspl('not in raw and raw.count('re.split(')==49
    imp='from re import split as _rspl\n'
    lines=raw.encode().splitlines(True)
    sites=sorted((n.lineno,n.col_offset)for n in ast.walk(ast.parse(raw))if isinstance(n,ast.Attribute)and n.attr=='split'and isinstance(n.value,ast.Name)and n.value.id=='re')
    assert len(sites)==47
    for line,col in reversed(sites):
        b=lines[line-1]
        assert b[col:col+9]==b're.split('
        lines[line-1]=b[:col]+b'_rspl'+b[col+8:]
    src=b''.join(lines).decode().replace('\nimport re\n','\nimport re\n'+imp)
    assert src.replace(imp,'').replace('_rspl(','re.split(')==raw
    nodes=list(ast.walk(ast.parse(src)))
    assert sum(isinstance(n,ast.Name)and n.id=='_rspl'and isinstance(n.ctx,ast.Load)for n in nodes)==47
    assert not any(isinstance(n,ast.Name)and n.id=='_rspl'and not isinstance(n.ctx,ast.Load)or isinstance(n,ast.arg)and n.arg=='_rspl'for n in nodes)
    if a!='split':
        start=src.index("            if(self.held_call=='Conditional payment not verified'")
        stop=src.index(':\n',start)
        old=src[start:stop]
        bare=old[14:].replace('self.held_call','why').replace('and len(calls)==1 ','')
        assert 'calls'not in bare and 'cap_stop'not in src
        helper='    def cap_stop(self,why):\n        return'+bare+'\n'
        after="            if len(calls)==1 and self.cap_stop(self.held_call)"
        fallback="        if self.cap_stop(getattr(self,'checkout_blocked','')):return self.decline_now(refuse)\n"
        i=src.index('    def finish(self,again:bool=False)')
        j=src.index('        if not self.offer_choices():',i)
        changed=src[:i]+helper+src[i:j]+fallback+src[j:start]+after+src[stop:]
        assert changed.replace(after,old).replace(helper,'').replace(fallback,'')==src
        src=changed
    assert len(src.encode())<900000
    compile(src,'trial.py','exec')
    return src
def reference(n):
    m,cs,b=K['panel'](n)if n not in ('loop-ties','turns','interaction')else (*E['panel'](n),None)
    if n=='turns':b=unpack(J/'turns-Codex.json.xz')['base94']
    if n in ('replies','ceilings'):b=unpack(J/'outcomes-Codex.json.xz')[n]['base94']
    if b is None:b=unpack(J/'extensions-Codex.json.xz')[n]['base94']
    return m,cs,b
def choices(n):
    return ('split','shared','bound95')if n in ('interaction','loop-ties','turns','ceilings','scheduled')else ('bound95',)
def pair(q,a):
    p=q/'arms'/(a+'.py')
    assert p.read_text()==build(a)
    return K['N']['H']['FIX']['load'](str(p))
def execute(job):
    q,n,a=job
    m,cs,b=reference(n)
    mod=pair(q,a)
    changes={}
    for k,c in cs.items():
        row=M['visit'](m,mod,c)
        if row!=b[k]:changes[k]=row
    for k in sorted(cs)[::-103]:assert M['visit'](m,mod,cs[k])==changes.get(k,b[k])
    (q/('decision-'+n+'-'+a+'.xz')).write_bytes(lzma.compress(pack(changes),preset=2))
    print(n,a,len(cs),len(changes),flush=True)
def score(q):
    f=J/'decision-Codex.json.xz'
    data=unpack(f)if not q else {}
    first=unpack(J/'extensions-Codex.json.xz')
    end=unpack(J/'finish-Codex.json.xz')
    results={}
    for n in panels:
        m,cs,b=reference(n)
        if q:data[n]={a:unpack(q/('decision-'+n+'-'+a+'.xz'))for a in choices(n)}
        assert set(data[n])==set(choices(n))and not data[n].get('split')
        r=results[n]=dict(inputs=sha(pack(cs)),baseline=sha(pack(b)),scores={})
        for a in ('base94',)+choices(n):
            stats=r['scores'][a]={}
            delta=data[n].get(a,{})
            assert delta.keys()<=cs.keys()
            for k,c in cs.items():
                target=delta.get(k,b[k])
                z=G['count'](c,b[k],target)
                if n in ('turns','loop-ties'):assert len(target['opening']['proposals'])==1
                prev=end['settled95'][n][k]if n in end['settled95']else first[n]['revised'].get(k,b[k])
                if a=='bound95':
                    z.update(previous_extra=G['count'](c,b[k],prev)['extra'],changed_vs_settled=int(prev!=target),
                             saved=len(prev['actions'])-len(target['actions']))
                for tag in ('all','script/'+c['script'],c['route'],'shape/'+str(c.get('shape','other'))):
                    stats.setdefault(tag,Counter()).update(z)
        print(n,[(a,[s['all'][t]for t in ('correct','lost','new','extra','contacts','local','sent','harmful','saved')])for a,s in r['scores'].items()],flush=True)
    if q:f.write_bytes(lzma.compress(pack(data),preset=3))
    doc=dict(archive=sha(f.read_bytes()),sources={a:T['meta'](build(a))for a in ('base94','split','shared','bound95')},results=results)
    if q:f.with_suffix('').write_text(json.dumps(doc,indent=1,sort_keys=True)+'\n')
    assert T['read'](f.with_suffix(''))==doc
def schedule(job):
    q,a=job
    archive=unpack(J/'decision-Codex.json.xz')
    groups=[]
    for n in panels:
        m,cs,b=reference(n)
        target=b|archive[n].get(a,{})
        keys=set(sorted(cs)[::61])|set(sorted(archive[n]['bound95'])[::17])
        keys.update(next(k for k in sorted(cs)if cs[k]['script']==s)for s in {v['script']for v in cs.values()})
        groups.append([(n,k,m,cs[k],target[k])for k in sorted(keys)])
    order=[z for t in zip_longest(*groups)for z in t if z]
    digests=[]
    for seq in (groups,[order],[order[::-1]]):
        results={}
        for block in seq:
            mod=pair(q,a)
            for n,k,m,c,expected in block:
                row=M['visit'](m,mod,c)
                assert row==expected,(n,k,a)
                results[n+'/'+k]=row
        digests.append(sha(pack(results)))
    assert len(set(digests))==1
    return dict(counts=Counter(v[0]for v in order),rows=len(order),schedules=digests)
if __name__=='__main__':
    q=Path(sys.argv[1])
    if sys.argv[1]=='--check':score(None)
    elif '--mixed'in sys.argv:
        with get_context('fork').Pool(2)as pool:
            names=('base94','bound95')
            doc=dict(zip(names,pool.map(schedule,[(q,n)for n in names])))
        (J/'schedules-Codex.json').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
        print(doc)
    else:
        for a in ('split','shared','bound95'):
            v=build(a)
            (q/'arms'/(a+'.py')).write_text(v)
            print(a,T['meta'](v),flush=True)
        if '--score'not in sys.argv:
            jobs=[(q,n,a)for a in ('bound95','split','shared')for n in panels if a in choices(n)and not (q/('decision-'+n+'-'+a+'.xz')).exists()]
            with get_context('fork').Pool(8,maxtasksperchild=3)as pool:pool.map(execute,jobs,chunksize=1)
        score(q)
