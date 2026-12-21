"""Check both wording variants and independent permission to change the cart."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
V=runpy.run_path(str(J/'caption-Codex.py'))
T,H,sha,pack,decode=[V[k]for k in ('T','H','sha','pack','decode')]
pin='8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a'
def align(raw):
    a=r"""and full(imprint+r'\. i (approve"""
    b=r"""and not _s(r'\b(cart|basket)\b',brief)and _s(r'" on (my|the) ',instruction)"""
    assert raw.count(a)==1
    s=raw.replace(a,b+a)
    assert sha(s.encode())==pin
    return s
def check_rows(rows,cs):
    assert set(rows)=={'v98','final','aligned'}
    stats={arm:T['assess'](cs,rows['v98'],t)for arm,t in rows.items()}
    for arm,r in stats.items():print(arm,r['total'],flush=True)
    assert len(stats['final']['adverse'])==12
    assert not stats['aligned']['adverse']and not stats['aligned']['higher']
    return stats
def check():
    f=J/'stress-Codex.json.xz'
    rows=decode(f)
    old=decode(A/'v97-build/survival-Codex.json.xz')
    new=decode(J/'survival-Codex.json.xz')
    d=decode(A/'v90-plan/caption-stress-Codex.json.xz')
    base=d['rows']['v89']['new']|decode(A/'v90-plan/change-wait-Codex.json.xz')['stress']|decode(A/'v93-plan/survival-Codex.json.xz')['stress']
    for group,delta,folder in [('v98',old,A/'v97-build'),('aligned',new,J)]:
        assert base|delta['stress']==rows[group]
        assert sha(pack(rows[group]))==json.loads((folder/'survival-Codex.json').read_bytes())['panels']['stress']['current']
    return json.loads(pack(dict(archive=sha(f.read_bytes()),stats=check_rows(rows,d['cases']))))
def test(q):
    source=(q/'arms/carry99.py').read_text()
    (q/'final.py').write_text(V['earlier'](source))
    (q/'aligned.py').write_text(source)
    d=decode(A/'v90-plan/caption-stress-Codex.json.xz')
    cs=d['cases']
    rows={}
    for arm,f in [('v98',A.parent/'agent_v98.py'),('final',q/'final.py'),('aligned',q/'aligned.py')]:
        pair=H['FIX']['load'](str(f))
        rows[arm]=json.loads(pack({k:H['visit'](pair,c)for k,c in sorted(cs.items(),reverse=True)}))
    assert align((q/'final.py').read_text())==(q/'aligned.py').read_text()
    check_rows(rows,cs)
    p=J/'stress-Codex.json.xz'
    if '--capture'in sys.argv:p.write_bytes(lzma.compress(pack(rows),preset=3))
    assert rows==decode(p)
    cs=T['contracts']()
    out=json.loads(pack({k:H['visit'](pair,c)for k,c in cs.items()}))
    assert out==decode(J/'caption-Codex.json.xz')['final']
    print('All 448 unchanged')
if __name__=='__main__':test(Path(sys.argv[1]))
