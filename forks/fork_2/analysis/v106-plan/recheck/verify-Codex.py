"""Rebuild both proposals, compare historical outputs, and reconcile the independent controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,lzma,sys,runpy
J=Path(__file__).resolve().parent
P=J.parent
F=P.parent.parent
V=runpy.run_path(str(J/'variants-Codex.py'))
read,sha,T=[V[k]for k in ('read','sha','T')]
def doc(n):return read(J/(n+'-Codex.json'))
def meta(raw):
    assert len(raw)<900000
    compile(raw,'trial.py','exec')
    return dict(sha256=sha(raw),bytes=len(raw),room=899999-len(raw))
def check():
    source=(F/'agent_v105.py').read_bytes()
    assert sha(source)==read(F/'agent_v105.json')['artifact']['sha256']==T['pin']
    legacy=T['variants'](source)
    all_meta={k:meta(t.encode())for k,t in legacy.items()}
    with TemporaryDirectory()as d:
        path=Path(d)/'inscribed.py'
        path.write_bytes(legacy['inscribed'].encode())
        all_meta.update({k:meta(t)for k,t in V['variants'](path).items()})
    selected=all_meta['scoped']
    assert selected['sha256']==runpy.run_path(str(J/'previous-Codex.py'))['pin']
    for n in ('interrupt','limits','path','screen-scoped','full-scoped','products'):
        assert sha((J/(n+'-Codex.json.xz')).read_bytes())==doc(n)['archive']
    for name in ('limits','interrupt'):
        assert all(m==all_meta[k]for k,m in doc(name)['programs'].items())
        s=doc(name)['stats']['scoped']['all']
        assert all(not s[k]for k in ('new','lost','charges','increased_edits','increased_charges','extra','contacts','exhausted','local','missed','unfinished'))
    g=doc('interrupt')['stats']
    assert (g['inscribed']['all']['lost'],g['inscribed']['all']['newly_missed'])==(384,768)
    assert (g['scoped']['all']['correct'],g['scoped']['all']['paid_expected'])==(960,1536)
    assert g['compact']==g['inscribed']
    limits=doc('limits')['stats']
    assert limits['clear']['all']['charges']==576 and limits['scoped']['all']['correct']==768
    assert doc('actions')['interrupt']['prevented']==576 and doc('actions')['limits']['prevented']==1008
    for new,old in [('screen-scoped','screen-inscribed'),('full-scoped','full-inscribed'),('products','products')]:
        h=read(P/(old+'-Codex.json'))
        assert doc(new)==dict(h,program=selected,**({'arm':'scoped'}if new!='products'else{}))
        assert (J/(new+'-Codex.json.xz')).read_bytes()==(P/(old+'-Codex.json.xz')).read_bytes()
    for n in ('sellers','prior'):assert doc(n)['program']==selected
    for tag in ('recheck','revised','snapshot'):
        f=P.parent/'v104-plan'/(tag+'-Codex.json.xz')
        d=json.loads(lzma.decompress(f.read_bytes()))
        matched={k:rows if k=='cases'else {'scoped':rows['renew']}for k,rows in d.items()}
        assert set(d)==set(matched)
        packed=json.dumps(matched,sort_keys=True,separators=(',',':')).encode()
        assert doc('sellers')['records'][tag]==dict(n=len(d['cases']),digest=sha(packed))
    assert doc('path')['cases']==48
    for n,row in doc('prior')['results'].items():
        d=json.loads(lzma.decompress((P/(n+'-Codex.json.xz')).read_bytes()))
        if n in ('contrast','continuity'):
            rows={panel+'/'+k:d['changes']['inscribed'][panel].get(k,b)for panel,g in d['base'].items()for k,b in g.items()}
        else:rows=d['rows']['inscribed']if n=='buyer'else d['results']['inscribed']['rows']
        assert row==dict(visits=len(rows),digest=sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()))
    assert sum(r['visits']for r in doc('prior')['results'].values())==4514
    return dict(selected='scoped',program=selected,control=all_meta['base105'],superseded=all_meta['inscribed'],
        observations=doc('actions'),digests={n:sha((J/(n+'-Codex.json')).read_bytes())for n in
        ('path','interrupt','limits','screen-scoped','full-scoped','prior','products','sellers')})
if __name__=='__main__':
    expected=check()
    dest=J/'verified-Codex.json'
    if '--capture'in sys.argv:dest.write_text(json.dumps(expected,indent=1,sort_keys=True)+'\n')
    assert read(dest)==expected
    print('Verified',expected['program'])
