"""Final disposable program. Attribute delivery to a unique charge field and repeat all paired stores."""
from pathlib import Path
import runpy,lzma,json,sys
from multiprocessing import get_context
from collections import Counter
J=Path(__file__).resolve().parent
K=runpy.run_path(str(J/'scope-Codex.py'))
L,R,S,D,B,X,T,pack,sha,read=[K[k]for k in ('L','R','S','D','B','X','T','pack','sha','read')]
P=X['P']
A=X['B']
def source(q):
    s=(q/'arms/scope96.py').read_text()
    assert T['meta'](s)==read(J/'scope-Codex.json')['programs']['scope96']
    old="_words(k).split()[:1]in(['shipping'],['delivery'])"
    new="_full(r'(shipping|delivery) (fee|cost|charge|surcharge|price|amount)s?',_words(k))"
    assert s.count(old)==2
    s=s.replace(old,new)
    compile(s,'scratch.py','exec')
    assert len(s.encode())<900000
    return s
def program(q,n):
    assert n=='terms96'
    p=q/'arms/terms96.py'
    assert T['meta'](p.read_text())==chosen
    return p
def run(g):
    if g in ('outdoor','cards'):
        S['run'].__globals__.update(q=q,program=program)
        S['run']((g,'terms96'))
        rows=D['unpack'](q/(g+'-terms96.xz'))
        assert rows==earlier[g]
        return g,dict(equal=True,n=len(rows),digest=sha(pack(rows)))
    mod=R['N']['H']['FIX']['load'](str(program(q,'terms96')))
    if g in custom:
        m,c=custom[g]
        ref=D['unpack'](J/('scope-Codex.json.xz'if g=='fees'else'limits-Codex.json.xz'))
        if g!='fees':ref=ref[g]
        b=ref['base95']
        expected=b|ref['scope96'if g=='fees'else'guard96']
    else:
        m,c,b=X['control'](g)
        expected=b|earlier[g]
    assert set(b)==set(c)==set(expected)
    changes={}
    obs={}
    for k in sorted(c,reverse=True):
        t=D['M']['visit'](m,mod,c[k])
        if t!=expected[k]:changes[k]=t
        obs[k]=t
    for k in sorted(c)[::89]:assert D['M']['visit'](m,mod,c[k])==obs[k]
    report=dict(n=len(c),inputs=sha(pack(c)),baseline=sha(pack(b)),target=sha(pack(obs)),changes=len(changes))
    if g in custom:
        report['stats']=S['metrics'](c,obs,b)
    else:
        st=Counter()
        for k,r in obs.items():st.update(D['G']['count'](c[k],b[k],r))
        report['stats']=dict(all=st)
    (q/('decision-'+g+'.xz')).write_bytes(lzma.compress(pack(changes),preset=2))
    (q/('decision-'+g+'.json')).write_text(json.dumps(report,sort_keys=True))
    print(g,len(c),len(changes),dict(report['stats']['all']),flush=True)
    return g,report
def summarize(res):
    t=Counter()
    for g in D['panels']:t.update(res[g]['stats']['all'])
    return t
def validate(doc):
    before=read(J/'full-Codex.json')
    assert doc['primary']==summarize(doc['results'])
    assert doc['program']['bytes']<900000
    for g in D['panels']+['beacon']:
        row=doc['results'][g]
        if not row['changes']:
            assert row['target']==before['results'][g]['candidate']and row['stats']['all']==before['results'][g]['stats']
    assert all(doc['results'][g]['equal']for g in ('outdoor','cards'))
    assert doc['primary']['n']==34640
    print(doc['primary'])
if __name__=='__main__':
    q=Path(sys.argv[1])
    f=J/'decision-Codex.json.xz'
    if '--check'not in sys.argv:
        trial=source(q)
        chosen=T['meta'](trial)
        print(chosen,flush=True)
        (q/'arms/terms96.py').write_text(trial)
        X['control'].__globals__.update(before=D['unpack'](P/'decision-Codex.json.xz'),modified=D['unpack'](A/'changes-Codex.json.xz'))
        earlier=D['unpack'](J/'full-Codex.json.xz')
        custom=B['decks']()|dict(limits=(R['visit'],L['cases']()),fees=(K['visit'],K['cases']()))
        targets=['fees','outdoor','cards','paper','water','field','between']+list(custom)[:-1]+[n for n in D['panels']if n not in ('paper','water','field','between')]+['beacon']
        assert len(set(targets))==len(targets)==30
        if '--score'not in sys.argv:
            with get_context('fork').Pool(7,maxtasksperchild=5)as pool:res=dict(pool.imap_unordered(run,targets))
        else:
            res={g:read(q/('decision-'+g+'.json'))for g in targets if g not in ('outdoor','cards')}
            for g in ('cards','outdoor'):
                t=D['unpack'](q/(g+'-terms96.xz'))
                assert earlier[g]==t
                res[g]=dict(equal=True,n=len(t),digest=sha(pack(t)))
        delta={g:D['unpack'](q/('decision-'+g+'.xz'))for g,v in res.items()if v.get('changes')}
        f.write_bytes(lzma.compress(pack(delta),preset=3))
        doc=dict(program=chosen,archive=sha(f.read_bytes()),primary=summarize(res),results=res)
        f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    doc=read(f.with_suffix(''))
    assert doc['archive']==sha(f.read_bytes())
    assert {g:len(v)for g,v in D['unpack'](f).items()}=={g:v['changes']for g,v in doc['results'].items()if v.get('changes')}
    validate(doc)
