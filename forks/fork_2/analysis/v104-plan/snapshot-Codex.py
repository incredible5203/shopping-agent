"""Probe conflicting identities, amounts and quantities on the changed-cart read."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'contrast-Codex.py'))
H,D,pack,sha,read=[W[k]for k in ('H','D','pack','sha','read')]
def study(q):
    m,cs=H['get']('nursery')
    seller=m.__globals__['Tidelog']
    original=seller.view
    def changed(shop):
        d=original(shop)
        if shop.recheck:
            rows=d['lines']
            row=rows[0]
            key=shop.c['fault']
            if key=='duplicate':rows.append(row.copy())
            if key=='unseen':row['item_id']='not-listed'
            if key=='ids':row['sku']='other'
            if key=='quantity':row['quantity']=row['qty']+1
            if key=='bool':row['qty']=True
            if key=='missing':del row['qty']
            if key=='extra':d['items']=[row]
            if key=='partial':rows.pop()
            if key=='price':del row['unit_price']
            if key=='total':d['total']+=1
            if key=='zero':row['qty']=0
        return d
    cs={p+'/'+k:dict(c,fault=p) for k,c in cs.items()if c['script']in ('decreased','substitute')and c['initial']==c['target']
        for p in ('control','duplicate','unseen','ids','quantity','bool','missing','extra','partial','price','total','zero')}
    data={}
    seller.view=changed
    try:
        for a in ('base103','renew'):
            path=q/f'arms/{a}.py'
            assert sha(path.read_bytes())==read(q/'meta.json')[a]['sha256']
            pair=H['load'](str(path))
            data[a]={k:H['visit'](m,pair,c)for k,c in cs.items()}
    finally:seller.view=original
    return dict(cases=cs,rows=data)
def score(d):
    stats={}
    for k,c in d['cases'].items():
        b,t=(d['rows'][a][k]for a in ('base103','renew'))
        assert t['contacts']==b['contacts']and len(t['actions'])<=len(b['actions'])
        for a in (b,t):assert not a['result']['paid']and not a['result']['writes']
        stats.setdefault(c['fault'],Counter()).update(n=1,changed=t!=b,results=b['result']!=t['result'])
    return stats
if __name__=='__main__':
    dst=J/'snapshot-Codex.json.xz'
    if len(sys.argv)>1:
        raw=lzma.compress(pack(study(Path(sys.argv[1]))),preset=3)
        if '--capture'in sys.argv:dst.write_bytes(raw)
        assert raw==dst.read_bytes()
    r=dict(archive=sha(dst.read_bytes()),stats=score(D['unpack'](dst)))
    if '--capture'in sys.argv:dst.with_suffix('').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert read(dst.with_suffix(''))==r
    print(r['stats'])
