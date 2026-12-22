"""Remap the two line insertions. Check every observed state change and explain the read differences."""
from pathlib import Path
import lzma,json,sys
K=Path(__file__).resolve().parent
B=K.parent/'v115-build'
D=K/'decision'
def line(n):return n+5+int(n>=8241)if n>=22 else n
def remap(events):
    for e in events:
        if len(e)>3:e[3]=line(e[3])
    return events
def compare():
    def trace(p):return json.loads(lzma.open(p/'trace-Codex.json.xz').read())
    a,b=trace(B),trace(D)
    left,right=[r['runs']['selected']for r in (a,b)]
    old={tuple(v[:-1]):v[-1]for v in remap(left.pop('sites'))}
    new={tuple(v[:-1]):v[-1]for v in right.pop('sites')}
    for t in left['transitions'].values():remap(t)
    assert a==b
    delta={i:new.get(i,0)-old.get(i,0)for i in set(old)|set(new)if new.get(i)!=old.get(i)}
    extra={('cancelled_order','get','Interview.note_reply',8036):586,
           ('cancelled_order','get','Interview.note_reply',8246):2555,
           ('cart_at','get','Interview.note_reply',8246):50,('grant_note','get','Interview.note_reply',8246):50}
    shift=delta.get(('items','get','CatalogRows.owner_of',3670),0)
    if shift:extra.update({(k,'get','CatalogRows.owner_of',l):shift for k,l in [('items',3670),('adopted',3668),('owners_seen',3670)]})
    assert delta==extra,delta
    def components(p):return json.loads((p/'components-Codex.json').read_bytes())['selected']
    x,y=components(B),components(D)
    remap(x['rows'])
    assert x==y
    return dict(order=len(a['order']),examples=len(left['transitions']),components=x['summary'],
                changes=[[*k,v]for k,v in sorted(delta.items())])
if __name__=='__main__':
    result=compare()
    path=K/'profile-diff-Codex.json'
    if '--write'in sys.argv:path.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    assert result==json.loads(path.read_bytes())
    print(result)
