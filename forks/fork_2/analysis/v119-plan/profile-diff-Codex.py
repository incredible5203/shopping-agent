"""Remap the module declarations and new reply branch. Check every observed state change and explain the read differences."""
from pathlib import Path
import lzma,json,sys
K=Path(__file__).resolve().parent
B=K.parent/'v118-build'
D=K/'final'
def line(n):return n+13*int(n>=22)+int(n>8255)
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
    extra={('mandate','get','Interview.note_reply',8269):176,('mandate','set','Interview.note_reply',8269):6,
        ('cart_pause','set','Interview.note_reply',8271):23,('resumed_at','get','Interview.note_reply',8271):23,
        ('grant_note','get','Interview.note_reply',8271):-23,('cart_at','get','Interview.note_reply',8271):-23,
        ('delivery_turn','get','Ending.purchase_hold',13121):-13,('msg_used','get','Ending.purchase_hold',13121):-13,
        ('msg_used','get','Runtime.opening_block',2124):-13,('personal_stop','get','Runtime.act',2172):13}
    shift=delta.get(('items','get','CatalogRows.owner_of',3692),0)
    if shift:extra.update({(k,'get','CatalogRows.owner_of',l):shift for k,l in [('items',3692),('adopted',3690),('owners_seen',3692)]})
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
