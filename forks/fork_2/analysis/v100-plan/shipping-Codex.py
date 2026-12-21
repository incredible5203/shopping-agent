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
    try:
        for a in ('base99','reply','delivery','joint'):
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
    assert data['base99']==data['reply']and data['delivery']==data['joint']
    stats={a:C['score']({'fee':cases},{'fee':data['base99']},{'fee':rows})for a,rows in data.items()}
    for a in ('base99','joint'):
        for k,r in stats[a].items():
            if k.startswith('fee/conditional'):print(a,k,r['correct'],r['lost'],r['new'],r['charges'],r['forbidden_ops'],flush=True)
    raw=lzma.compress(pack(dict(cases=cases,rows=data)),preset=3)
    (J/'shipping-Codex.json.xz').write_bytes(raw)
    (J/'shipping-Codex.json').write_text(json.dumps(dict(archive=sha(raw),stats=stats),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':study(Path(sys.argv[1]))
