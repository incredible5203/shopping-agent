"""Distinguish a changed task or state transition from a changed count of owner cache reads."""
from pathlib import Path
import json,lzma,sys,hashlib
J=Path(__file__).resolve().parent
def compare(raw):
    a,b=[json.loads(lzma.decompress(x))for x in ((J/'trace-Codex.json.xz').read_bytes(),raw)]
    assert a['order']==b['order'] and len(a['order'])==1222
    r,t=[v['runs']['basket106']for v in (a,b)]
    assert r['initial']==t['initial']and r['transitions']==t['transitions']
    old,new=[{tuple(row[:-1]):row[-1] for row in x['sites']}for x in (r,t)]
    assert old.keys()==new.keys()
    delta=[[*k,old[k],new[k]] for k in sorted(old) if old[k]!=new[k]]
    scope={(k,'get','CatalogRows.owner_of',line)for k,line in [('adopted',3657),('items',3659),('owners_seen',3659)]}
    assert not delta or {tuple(row[:4])for row in delta}==scope
    assert len({row[-1]-row[-2]for row in delta})<=1
    return dict(archive=hashlib.sha256(raw).hexdigest(),visits=len(a['order']),transitions=len(r['transitions']),
        first=sum(old.values()),second=sum(new.values()),different=delta)
if __name__=='__main__':
    dst=J/'repeat-Codex.json.xz'
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        for filename in ('residual-Codex.json','residual-Codex.json.xz','components-Codex.json'):
            assert (q/filename).read_bytes()==(J/filename).read_bytes()
        raw=(q/'trace-Codex.json.xz').read_bytes()
        result=compare(raw)
        if '--capture'in sys.argv:
            dst.write_bytes(raw)
            dst.with_suffix('').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
        print(result)
    else:
        assert compare(dst.read_bytes())==json.loads(dst.with_suffix('').read_bytes())
        print('Verified repeat observation')
