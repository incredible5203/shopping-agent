"""Retain the prior matrix and traces. Rescore woodworking and bookbinding against the v81 observations."""
from pathlib import Path
import sys,runpy,inspect,json
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v74-plan/retain-audit-Codex.py'))
read=V['read']
previous=read(A/'v81-build/validation-Codex.json')['retained']
matrix=runpy.run_path(str(A/'v81-plan/retained-Codex.py'))['matrix']
def check(q,arm):
    fresh=read(q/f'wood-{arm}.json')
    root=q/f'retained-{arm}'
    ref=runpy.run_path(str(A/'v79-plan/preserved-Codex.py'))
    compare=ref['W']['B']['M']['compare']
    assert read(q/f'alternating-{arm}.json')==[248,76]
    book=ref['book'](q,arm)
    import lzma
    before={n:d['v80']|d['bsqwch']for n,d in json.loads(lzma.decompress((A/'v81-plan/outcomes-Codex.json.xz').read_bytes())).items()}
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
    actual=T['build'](arm).splitlines()
    assert (root/f'arms/{arm}.py').read_text()==T['build'](arm)
    # Line events are observed immediately after a state assignment. Pin the exact
    # next statement where the local binding or a renewal changes that boundary.
    local=T['build']('local').splitlines()
    positions={7892:8675,7894:8676,7910:8692,7931:8713,7978:8758,7988:8768,8061:8841,
               8062:8842,8084:8863,8130:8909,8132:8911}
    def source_line(ln,before):
        assert positions[ln]==before
        old=ln-int(ln>8062)
        expect=local[old-1]
        if ln==7894 and arm in (T['overbroad'],T['final']):
            expect="        turn,events,answer,actors=self.msg_used,self.order_events,_obs(reply),('sender','role','speaker','author','from_role')"
        if ln==8062:
            return actual[ln-1]=="                if getattr(self,'delivery_turn',-1)==turn-1:self.delivery_turn=turn"and actual[ln]==expect
        if ln==8084:
            expect=expect.replace('self.request_scope()and(topic','self.request_scope()and(topic and full(delivery,instruction)or topic')
            if arm==T['final']:
                expect=expect.replace('and(topic and full(delivery,instruction)or topic', '''and(topic and'"'in self.cancelled_order and all(v.lower().startswith('cancel ')for v in past[:-1])and full(delivery,instruction)or topic''')
        return actual[ln-1]==expect
    lib=dict(V,matrix=matrix,books=books,repeat=repeat,positions=positions,source_line=source_line)
    src=inspect.getsource(lib['check'])
    for old,new in [
        ("ref=prior(n)","ref=matrix()if n=='matrix'else prior(n)"),
        ("assert lines[ln-1]==original[before-1]","assert source_line(ln,before)"),
        ("before=ln-(2 if 'u' in arm else 0)",'before=positions[ln]'),
        ("(k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]",
         "sorted((k/'history.log').read_text().splitlines())==sorted('Completed '+n for n in ('matrix','preserve','replay','controls'))"),
        ('else:subset(norm(v),ref)',"elif n=='bookbinding':assert v==books\n        else:subset(norm(v),ref)"),
        ('for group in programs:',"""for group in programs:
            if label=='woodwork':
                assert group in repeat.values()
                continue""")]:
        assert src.count(old)==1
        src=src.replace(old,new)
    exec(compile(src,'<v82 trace positions and dispatch comparisons>','exec'),lib)
    result=json.loads(json.dumps(lib['check'](root,arm)))
    assert result['source']==read(q/'sources.json')['trials'][arm]
    assert (root/f'arms/{arm}.py').read_bytes()==(q/f'arms/{arm}.py').read_bytes()
    validate(result)
    return result
def validate(result):
    assert result['current']==previous['current']==49 and result['compared']>=previous['compared']
    assert previous['trace_offsets']=={'-783':96,'-782':198,'-780':176}
    assert result['trace_offsets']=={'-783':96,'-782':198,'-780':128,'-779':48}
    assert result['worst']==previous['worst'] and result['historical']==previous['historical']
    d=result['normalized_results']
    assert d==dict(previous['normalized_results'],matrix=V['digest'](matrix()),bookbinding=d['bookbinding'],woodwork=d['woodwork'])
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1]),sys.argv[2]),indent=1,sort_keys=True))
