"""Perturb only the saved preparation context. Probe the cancellation gate separately from the seller."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'replay-Codex.py'))
E=runpy.run_path(str(J.parent/'v119-plan/conditions-Codex.py'))
def main(q,out):
    inputs=R['raw'](out/'challenge-Codex.json.xz')['inputs']
    api,_,_=E['air']()
    class Shop(api['Pressroom']):
        def __init__(s,c):
            super().__init__(c)
            for record in s.items.values():record['attributes']['material']='steel'
    api['Pressroom']=Shop
    path=q/'arms/selected.py'
    assert R['sha'](path.read_bytes())==json.loads((q/'meta.json').read_text())['selected']['sha256']
    rows={};by={}
    for mode in ('unaltered','old-message','old-cart','missing'):
        pair=api['FIX']['load'](str(path))
        cl=pair[0].Loom
        note=cl.note_reply
        def inspect(s,*args,**kw):
            if s.msg_used==len(c['answers'])-1:
                turn,cart,term=s.restart
                if mode=='old-message':s.restart=turn-1,cart,term
                if mode=='old-cart':s.restart=turn,cart-1,term
                if mode=='missing':del s.restart
            value=note(s,*args,**kw)
            if s.msg_used==len(c['answers']):
                assert s.cancelled_order
                t,cart=s.msg_used,s.cart_at
                try:
                    gate['now']=s.refusal_stands()
                    s.msg_used=t+1
                    gate['next']=s.refusal_stands()
                    s.msg_used=t
                    s.cart_at=cart+1
                    gate['same_message_new_cart']=s.refusal_stands()
                finally:s.msg_used,s.cart_at=t,cart
            return value
        cl.note_reply=inspect
        by[mode]=stats=Counter()
        for key,c in inputs.items():
            if key.split('/')[0]not in ('approval','renew-late','renew-spaced'):continue
            if '--plain'in sys.argv:
                c=dict(c,request=c['request'].replace(' with material: steel',''))
            gate={}
            v=json.loads(R['pack'](api['visit'](pair,c)))
            errors=E['score'](dict(c,pay=c['pay']and mode=='unaltered'),v)
            assert not errors and gate['next'] and bool(gate['now'])==(mode!='unaltered'),(mode,key,gate,errors)
            rows[mode+'/'+key]=dict(gate=gate,visit=v,errors=errors)
            stats.update(n=1,paid=int(bool(v['result']['charge'])),open_now=int(not gate['now']),
                         open_later=int(not gate['next']),open_after_cart_move=int(not gate['same_message_new_cart']))
    R['save'](out,'expiry',rows,dict(by=by))
    print(by)
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
