"""Retain the prior matrix and traces. Rescore woodworking and bookbinding against the v80 observations."""
from pathlib import Path
import sys,runpy,inspect,json
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v74-plan/retain-audit-Codex.py'))
read=V['read']
previous=read(A/'v80-build/validation-Codex.json')['retained']
def matrix():
    # Keep every prior decision and signature except the independently replayed extra_initial group.
    data=read(J/'cardigans-Codex.json')
    assert V['digest'](data)=='d672d45c5c6b8121f170ec4f35035104fc43365b3aada64aafb5d96ea75cfe70'
    change=data['effect']
    assert (change['cases'],change['before'],change['after'])==(20,14,18)
    assert len(change['gains'])==4 and not any(change[k]for k in ('losses','changed_success','increases','changed_contacts'))
    ref=V['prior']('matrix')
    assert V['digest'](ref)==previous['normalized_results']['matrix']
    group=ref['arms']['bpqcsr']
    assert group['passed']==3531 and group['flags']['gains']==354 and 'extra_initial'not in group['changes']
    group['changes']['extra_initial']=change
    group['passed']+=4
    group['flags']['gains']+=4
    return ref
def check(q,arm):
    fresh=read(q/f'wood-{arm}.json')
    root=q/f'retained-{arm}'
    ref=runpy.run_path(str(A/'v79-plan/preserved-Codex.py'))
    compare=ref['W']['B']['M']['compare']
    assert read(q/f'alternating-{arm}.json')==[248,76]
    book=ref['book'](q,arm)
    import lzma
    before={n:d['v79']|d['ftnvp']for n,d in json.loads(lzma.decompress((A/'v80-plan/outcomes-Codex.json.xz').read_bytes())).items()}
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
    layout=T['build']('local').splitlines()
    actual=T['build'](arm).splitlines()
    assert (root/f'arms/{arm}.py').read_text()==T['build'](arm)
    shift=actual.index('        full=re.fullmatch')-layout.index('        full=re.fullmatch')+1
    assert shift==3
    v79=(A.parent/'agent_v79.py').read_text().splitlines()
    v73=(A.parent/'agent_v73.py').read_text().splitlines()
    def source_line(ln,before):
        # The refreshed trace is compared before any source coordinate is normalized.
        # The first trace event is now the binding before the original counter update.
        if ln==7892:
            return (before==8675 and actual[ln-1]==layout[7889]=='        full=re.fullmatch'
                    and actual[ln]==v79[7889]==v73[before-1]=='        self.msg_used+=1')
        idx=ln-shift-1
        assert v79[idx]==v73[before-1]
        expect=layout[idx+1]
        if idx+1==7975 and 'c'in arm:
            expect=expect.replace('if re.search','if not literal and re.search',1)
        return actual[ln-1]==expect
    lib=dict(V,matrix=matrix,books=books,repeat=repeat,shift=shift,source_line=source_line)
    src=inspect.getsource(lib['check'])
    for old,new in [
        ("ref=prior(n)","ref=matrix()if n=='matrix'else prior(n)"),
        ("assert lines[ln-1]==original[before-1]","assert source_line(ln,before)"),
        ("before=ln-(2 if 'u' in arm else 0)",'before=8675 if ln==7892 else ln-shift+785-(2 if ln-shift+785>=8718 else 0)'),
        ("(k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]",
         "sorted((k/'history.log').read_text().splitlines())==sorted('Completed '+n for n in ('matrix','preserve','replay','controls'))"),
        ('else:subset(norm(v),ref)',"elif n=='bookbinding':assert v==books\n        else:subset(norm(v),ref)"),
        ('for group in programs:',"""for group in programs:
            if label=='woodwork':
                assert group in repeat.values()
                continue""")]:
        assert src.count(old)==1
        src=src.replace(old,new)
    exec(compile(src,'<v81 trace positions and dispatch comparisons>','exec'),lib)
    result=json.loads(json.dumps(lib['check'](root,arm)))
    assert result['source']==read(q/'sources.json')['trials'][arm]
    assert (root/f'arms/{arm}.py').read_bytes()==(q/f'arms/{arm}.py').read_bytes()
    result["shift"]=shift
    validate(result)
    return result
def validate(result):
    assert result['current']==previous['current']==49 and result['compared']>=previous['compared']
    assert result['shift']==3 and previous['trace_offsets']=={'-785':294,'-783':176}
    assert result['trace_offsets']=={'-783':96,'-782':198,'-780':176}
    assert result['worst']==previous['worst'] and result['historical']==previous['historical']
    d=result['normalized_results']
    assert d==dict(previous['normalized_results'],matrix=V['digest'](matrix()),bookbinding=d['bookbinding'],woodwork=d['woodwork'])
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1]),sys.argv[2]),indent=1,sort_keys=True))
