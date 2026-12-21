"""Audit every changed chronological visit and recount limits before any interpretation of end state."""
from pathlib import Path
from collections import Counter
import sys,runpy,json,lzma
J=Path(__file__).resolve().parent
U=runpy.run_path(str(J/'full-Codex.py'))
read,D,X,G,sha,pack=[U[k]for k in ('read','D','X','G','sha','pack')]
def run():
    groups,base=U['setup']()
    delta=D['unpack'](J/'full-inscribed-Codex.json.xz')
    stats=U['summarize'](groups,base,delta)
    assert stats==read(J/'full-inscribed-Codex.json')['stats']
    record={}
    for n,rows in groups.items():
        for k,(m,c)in rows.items():
            b=base[n][k]
            t=delta[n].get(k,b)
            r=X['evaluate'](c,b,t)
            if t==b:continue
            assert n=='staged'and not c['allowed']and not c['expected']['paid']
            assert G['errors'](c,t)<=G['errors'](c,b)
            assert t['contacts']==b['contacts']and t['effort']['requests']<=b['effort']['requests']
            assert not t['result']['paid']and not t['result']['receipt']and t['result']['end']=='refuse'
            assert t['result']['writes']==b['result']['writes']and t['result']['cart']==b['result']['cart']
            assert t['actions'][:-1]==b['actions'][:-1]and t['actions'][-1]['role']=='refuse'
            assert b['actions'][-1]['role']==('buy'if b['result']['paid']else 'refuse')
            assert len(t['actions'])<=c['limit']
            label='payment'if b['result']['paid']else 'already-blocked'
            row=[c['script'],c['policy'],c['mode'],c['shape'],label,len(b['result']['writes']),len(t['attempts'])-len(b['attempts'])]
            record[k]=row
    return record
def report(rows):
    groups={}
    for k,(script,policy,mode,shape,label,written,extra)in rows.items():
        for g in ('all',script,'policy/'+policy,'mode/'+mode,'shape/'+shape):
            groups.setdefault(g,Counter()).update(n=1,charges_prevented=int(label=='payment'),remaining_writes=written,added_proposals=extra)
    assert groups['all']==dict(n=1152,charges_prevented=864,remaining_writes=1536,added_proposals=1008)
    return dict(groups=groups,digest=sha(pack(rows)))
if __name__=='__main__':
    dest=J/'decisions-Codex.json.xz'
    if '--capture'in sys.argv:
        rows=run()
        dest.write_bytes(lzma.compress(pack(rows),preset=3))
        dest.with_suffix('').write_text(json.dumps(report(rows),sort_keys=True,indent=1)+'\n')
    doc=report(D['unpack'](dest))
    assert doc==read(dest.with_suffix(''))
    print(doc['groups']['all'])
