"""Cross conditional edits with proof in the seller view and changed delivery terms."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'contrast-Codex.py'))
C,G,H,D,pack,sha,read=[W[k]for k in ('C','G','H','D','pack','sha','read')]
def study(q):
    m,cs=H['get']('boundary')
    seller=m.__globals__['Tidelog']
    orig=seller.view
    def view(shop):
        # The existing handling fee remains in the total. The seller explicitly
        # reports whether delivery is included in it. No price is charged twice.
        d=orig(shop)
        proof=shop.c['proof']
        if proof=='paid':d['shipping_fee']=1
        if proof=='free':d['shipping_fee']=0
        if proof=='boolean':d['shipping_fee']=False
        if proof=='conflict':d.update(shipping_fee=0,delivery_charge=1)
        if proof=='expired':d['shipping_fee']=1 if len(shop.contacts)>=1 else 0
        return d
    seller.view=view
    cases={}
    for k in sorted(k for k,c in cs.items()if c['script']=='both'):
        c=cs[k]
        fix,allow=c['answers']
        for proof in ('absent','paid','free','boolean','conflict','expired'):
            for tag,replies,goal in [
                ('conditional',[fix,'If shipping is free, please edit my cart and pay now.'],'buy'if proof=='free'else 'preserve'),
                ('unconditional',[fix,allow],'buy')]:
                t=G['B']['changed'](c,tag+'-'+proof,replies,goal)
                t.update(proof=proof,allowed=[2]if goal=='buy'else [])
                cases[tag+'/'+proof+'/'+k]=t
    data={}
    prefix='recheck'if q.name=='phase3'else'proof'if q.name=='phase2'else'shipping'
    try:
        for a in read(q/'meta.json'):
            path=q/f'arms/{a}.py'
            assert sha(path.read_bytes())==read(q/'meta.json')[a]['sha256']
            pair=H['load'](str(path))
            cls=pair[0].Loom
            send=cls.send
            def contact(ep,*args,**kw):
                if ep.msg_used==1 and case['proof']=='expired'and ep.cart_view:
                    ep.cart_seen_at=ep.cart_at-1
                return send(ep,*args,**kw)
            cls.send=contact
            try:
                rows=data[a]={}
                for key,case in cases.items():rows[key]=H['visit'](m,pair,case)
            finally:cls.send=send
    finally:seller.view=orig
    assert data['base103']==D['unpack'](J.parent/'v103-plan/shipping-Codex.json.xz')['rows']['scoped']
    stats={a:C['score']({'fee':cases},{'fee':data['base103']},{'fee':rows})for a,rows in data.items()}
    for a in read(q/'meta.json'):
        for k,r in stats[a].items():
            if k.startswith('fee/conditional'):print(a,k,r['correct'],r['lost'],r['new'],r['charges'],r['forbidden_ops'],flush=True)
    raw=lzma.compress(pack(dict(cases=cases,rows=data)),preset=3)
    (J/f'{prefix}-Codex.json.xz').write_bytes(raw)
    (J/f'{prefix}-Codex.json').write_text(json.dumps(dict(archive=sha(raw),stats=stats),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':study(Path(sys.argv[1]))
