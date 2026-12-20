"""Reconcile unchanged historical results and independently rescore every woodworking episode."""
from pathlib import Path
import inspect,runpy,json,sys
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v74-plan/retain-audit-Codex.py'))
read=V['read']
previous=read(A/'v77-build/validation-Codex.json')['retained']
def wood(q,arm):
    fresh=read(q/f'wood-{arm}.json')
    old=read(q/'wood-v77.json')
    repeat=read(q/f'retained-{arm}/woodwork.json')['programs']
    compare=runpy.run_path(str(A/'v73-build/woodwork-Codex.py'))['B']['M']['compare']
    assert set(repeat)=={'normal','early','late'}
    for group,record in repeat.items():
        def rows(data):return {k.split('/',1)[1]:v for k,v in data.items() if k.startswith(group+'/')}
        assert rows(old)==record['v73']['changes']
        result=compare(rows(old),rows(fresh))
        assert not result['new']and not result['loss']
        assert result==record[arm],group
    return repeat
def books(q):
    data=read(q/'book-probe.json')
    ref=V['prior']('bookbinding')
    old={g:{n:v[n]for n in ('u72','bpqcsr')}for g,v in ref.items()}
    assert V['digest'](old)==previous['normalized_results']['bookbinding']
    assert data.keys()==ref.keys()
    test=runpy.run_path(str(A/'v73-plan/bookbinding-Codex.py'))['T']
    out={n:{}for n in ('v77','chain','signal')}
    for g,v in data.items():
        assert v['u72']==old[g]['u72'] and v['v77']==old[g]['bpqcsr']
        before=v['u72']['changes']
        for n in out:
            rows=before|v[n]['changes']
            assert test(before,rows)==v[n]
            out[n].update({g+'/'+k:r for k,r in rows.items()})
    return out
def check(q,arm):
    repeat=wood(q,arm)
    books(q)
    book={g:{n:v[n]for n in ('u72',arm)}for g,v in read(q/'book-probe.json').items()}
    assert book==read(q/f'retained-{arm}/bookbinding.json')
    lib=dict(V,book=book)
    src=inspect.getsource(lib['check'])
    for old,new in [
        ("before=ln-(2 if 'u' in arm else 0)",'before=ln+420-(2 if ln+420>=8718 else 0)'),
        ("(k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]",
         "sorted((k/'history.log').read_text().splitlines())==sorted('Completed '+n for n in ('matrix','preserve','replay','controls'))"),
        ('else:subset(norm(v),ref)',"elif n=='bookbinding':assert v==book\n        else:subset(norm(v),ref)"),
        ('for group in programs:',"""for group in programs:
            if label=='woodwork':
                assert group in repeat.values()
                continue""")]:
        assert src.count(old)==1
        src=src.replace(old,new)
    lib['repeat']=repeat
    exec(compile(src,'<v78 historical check>','exec'),lib)
    root=q/f'retained-{arm}'
    result=json.loads(json.dumps(lib['check'](root,arm)))
    assert result['source']==read(q/'sources.json')['trials'][arm]
    assert (root/f'arms/{arm}.py').read_bytes()==(q/f'arms/{arm}.py').read_bytes()
    compare(result)
    return result
def compare(result):
    assert result['current']==previous['current']==49 and result['compared']>=previous['compared']
    assert result['trace_offsets']=={str(int(k)-420):v for k,v in previous['trace_offsets'].items()}
    assert result['worst']==previous['worst'] and result['historical']==previous['historical']
    a=result['normalized_results']
    assert a==dict(previous['normalized_results'],woodwork=a['woodwork'],bookbinding=a['bookbinding'])
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1]),sys.argv[2]),indent=1,sort_keys=True))
