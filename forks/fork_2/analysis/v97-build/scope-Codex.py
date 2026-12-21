"""Reconcile each additional wait with its exact proposed trace before admitting any new observation."""
from pathlib import Path
from hashlib import sha256
import sys,json,lzma
J=Path(__file__).resolve().parent
A=J.parent/'v96-review'
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
sha=lambda v:sha256(v).hexdigest()
read=lambda p:json.loads(p.read_bytes())
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
def rows():return unpack(J/'scope-Codex.json.xz')
def check(b,t):
    assert b.keys()==t.keys() and b['contacts']==t['contacts']and b['effort']==t['effort']
    assert all(t[x]==b[x]for x in b.keys()-{'frames','result','actions','attempts'})
    for old,new in zip(b['frames'],t['frames'],strict=True):
        assert all(old[f]==new[f]for f in old.keys()-{'guard','left','step','term'})
        if old.get('guard')!=new.get('guard'):assert not old.get('guard')and new['guard']
        if old.get('term')!=new.get('term'):assert old.get('term')is None and new.get('term')
    if t['result']!=b['result']:
        assert b['result']['paid']>0 and not b['result']['writes']
        assert t['result']==dict(b['result'],end='refuse',receipt={},paid=0)
        assert len(t['actions'])==len(b['actions'])==2 and t['actions'][0]==b['actions'][0]
        assert not any(v['role']=='buy'for v in t['actions'])
    else:assert t['actions']==b['actions']and t['attempts']==b['attempts']
    return int(t['result']!=b['result']),len(t['attempts'])-len(b['attempts'])
def reference():
    doc=read(A/'pair-Codex.json')
    stats=read(A/'verified-Codex.json')['pair']['primary']
    change=read(J/'scope-Codex.json')
    assert sha((J/'scope-Codex.json.xz').read_bytes())==change['archive']
    base=unpack(A/'pair-Codex.json.xz')
    for n,r in rows().items():
        v=change['panels'][n]
        assert v['before']==doc['results'][n]['observed']
        doc['results'][n]['observed']=v['after']
        gains,extra=map(sum,zip(*(check(base[n][k],t)for k,t in r.items())))
        assert (gains,extra,len(r))==(v['gains'],v['attempts'],v['changes'])
        stats['correct']+=gains
        stats['gains']+=gains
        stats['charges']-=gains
        stats['attempts']+=extra
    return doc,stats
if __name__=='__main__':
    q=Path(sys.argv[1])
    proposed=unpack(A/'pair-Codex.json.xz')
    report={}
    overlay={}
    for n,expected in [('field',16),('scope',4),('tape',0)]:
        raw=unpack(q/(n+'-diverged.xz'))
        source=proposed[n]
        r=overlay[n]={k:raw[k]for k in source if raw[k]!=source[k]}
        original=sha(pack(raw|source))
        assert original==read(A/'pair-Codex.json')['results'][n]['observed']
        gains,extra=map(sum,zip(*(check(source[k],t)for k,t in r.items())))
        assert gains==expected
        report[n]=dict(before=original,after=sha(pack(raw)),gains=gains,attempts=extra,changes=len(r))
    out=lzma.compress(pack(overlay),preset=3)
    (J/'scope-Codex.json.xz').write_bytes(out)
    (J/'scope-Codex.json').write_text(json.dumps(dict(panels=report,archive=sha(out)),indent=1,sort_keys=True)+'\n')
    print(reference()[1])
