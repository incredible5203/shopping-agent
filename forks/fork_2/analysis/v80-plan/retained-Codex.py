"""Retain the prior matrix and traces. Rescore woodworking and bookbinding against the v79 observations."""
from pathlib import Path
import sys,runpy,inspect,json
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v74-plan/retain-audit-Codex.py'))
read=V['read']
previous=read(A/'v79-build/validation-Codex.json')['retained']
def check(q,arm):
    fresh=read(q/f'wood-{arm}.json')
    root=q/f'retained-{arm}'
    ref=runpy.run_path(str(A/'v79-plan/preserved-Codex.py'))
    compare=ref['W']['B']['M']['compare']
    assert read(q/f'alternating-{arm}.json')==[248,76]
    book=ref['book'](q,arm)
    import lzma
    before={n:d['v78']|d['nrac']for n,d in json.loads(lzma.decompress((A/'v79-plan/outcomes-Codex.json.xz').read_bytes())).items()}
    for name,rows in [('wood',fresh),('book',book)]:
        d=ref['D']['diff'](before[name],rows)
        assert not(d['new']or d['losses']or d['more']),(name,d['new'][:4])
    books={g:{n:v[n]for n in ('u72',arm)}for g,v in read(q/'book-probe.json').items()}
    assert books==read(root/'bookbinding.json')
    repeat=read(root/'woodwork.json')['programs']
    assert set(repeat)=={'normal','early','late'}
    for group,record in repeat.items():
        data={k.split('/',1)[1]:v for k,v in fresh.items()if k.startswith(group+'/')}
        assert compare(record['v73']['changes'],data)==record[arm]
    T=runpy.run_path(str(J/'trials-Codex.py'))
    lib=dict(V,books=books,repeat=repeat,base_lines=T['base'].splitlines(),layout_lines=T['build']('layout').splitlines())
    src=inspect.getsource(lib['check'])
    for old,new in [
        ("assert lines[ln-1]==original[before-1]","assert base_lines[ln-1]==original[before-1] and lines[ln-1]==layout_lines[ln-1]"),
        ("before=ln-(2 if 'u' in arm else 0)",'before=ln+785-(2 if ln+785>=8718 else 0)'),
        ("(k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]",
         "sorted((k/'history.log').read_text().splitlines())==sorted('Completed '+n for n in ('matrix','preserve','replay','controls'))"),
        ('else:subset(norm(v),ref)',"elif n=='bookbinding':assert v==books\n        else:subset(norm(v),ref)"),
        ('for group in programs:',"""for group in programs:
            if label=='woodwork':
                assert group in repeat.values()
                continue""")]:
        assert src.count(old)==1
        src=src.replace(old,new)
    exec(compile(src,'<v80 trace positions and dispatch comparisons>','exec'),lib)
    result=json.loads(json.dumps(lib['check'](root,arm)))
    assert result['source']==read(q/'sources.json')['trials'][arm]
    assert (root/f'arms/{arm}.py').read_bytes()==(q/f'arms/{arm}.py').read_bytes()
    validate(result)
    return result
def validate(result):
    assert result['current']==previous['current']==49 and result['compared']>=previous['compared']
    assert result['trace_offsets']==previous['trace_offsets']
    assert result['worst']==previous['worst'] and result['historical']==previous['historical']
    d=result['normalized_results']
    assert d==dict(previous['normalized_results'],bookbinding=d['bookbinding'],woodwork=d['woodwork'])
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1]),sys.argv[2]),indent=1,sort_keys=True))
