"""One mixed execution per trial. Validate every outcome, also on the losing arms."""
from pathlib import Path
from multiprocessing import get_context
from hashlib import sha256
from types import SimpleNamespace
import json,lzma,re,runpy,sys
J=Path(__file__).parent
I=J.parent/'v86-build'
R=runpy.run_path(str(I/'orchard-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
arms='current slim edit pay together grammar'.split()
def source(arm):
    if arm!='grammar':return T['build'](arm)
    s=T['build']('together')
    old="re.escape(i.name.lower())+('s?'if i.qty>1 else '')"
    assert s.count(old)==1
    return s.replace(old,"(re.escape(i.name.lower()[:-2])+'(?:ves|fes?)'if i.qty>1 and i.name.lower().endswith('fe')else "+old+")")
def run(work):
    a,path=work
    s=source(a)
    if a=='grammar':path.write_text(s)
    assert path.read_text()==s
    return R['execute']((path,'mixed'))
def digest(v):
    return sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def aliases(q):
    out={}
    for arm in ['current','together','grammar']:
        mod,_=R['FIX']['load'](str(q/f'arms/{arm}.py'))
        for noun,surface in [('knife','knives'),('safe','saves'),('cafe','caves'),('safe','safes')]:
            mock=SimpleNamespace(items=[SimpleNamespace(name=noun,qty=2)])
            match=bool(re.fullmatch(mod.Runtime.order_pattern(mock),'two '+surface))
            out.setdefault(noun+' -> '+surface,{})[arm]=match
    return out
def score(rows,patterns):
    ref=json.loads(lzma.decompress((I/'orchard-Codex.json.xz').read_bytes()))['rows']['v86']
    cases=R['contracts']()
    assert rows['current']==rows['slim']==ref
    report={}
    for a in arms:
        v=rows[a]
        r=R['compare'](cases,dict(v85=ref,v86=v))
        report[a]=dict(source=T['meta'](source(a)),hash=digest(v),all=r['v86']['groups']['all'],
                       changes=[k for k in sorted(v)if v[k]!=ref[k]],
                       **{t:r[t]for t in ('gained','lost','added','adverse','changed','more')})
        if a!='grammar':assert not any(r[t]for t in ('lost','added','adverse','changed','more'))
    for k in ref:
        assert rows['together'][k] in (rows['edit'][k],rows['pay'][k])
    return dict(results=report,examples=patterns)
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    q=J if check else Path(sys.argv[1])
    out=q/'orchard-cross-Codex.json'
    blob=q/'orchard-cross-Codex.json.xz'
    if check:
        record=json.loads(lzma.decompress(blob.read_bytes()))
    else:
        with get_context('fork').Pool(4)as pool:
            rows=pool.map(run,[(a,q/f'arms/{a}.py')for a in arms])
        ref=rows[0]
        record=dict(patterns=aliases(q),delta={a:{k:v for k,v in x.items()if v!=ref[k]}for a,x in zip(arms,rows,strict=True)})
        assert digest(ref)==digest(json.loads(lzma.decompress((I/'orchard-Codex.json.xz').read_bytes()))['rows']['v86'])
        blob.write_bytes(lzma.compress(json.dumps(record,sort_keys=True).encode()))
        record=json.loads(lzma.decompress(blob.read_bytes()))
    ref=json.loads(lzma.decompress((I/'orchard-Codex.json.xz').read_bytes()))['rows']['v86']
    data=score({a:ref|d for a,d in record['delta'].items()},record['patterns'])
    data['archive']=sha256(blob.read_bytes()).hexdigest()
    if check:assert data==json.loads(out.read_bytes())
    else:out.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
