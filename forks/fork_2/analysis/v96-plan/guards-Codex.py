"""Perturb refusal prerequisites on live local episodes. Restore each field before the next test."""
from pathlib import Path
from collections import Counter
import json,sys,runpy,types,inspect
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'decision-Codex.py'))
R,S,D,B,X,T,pack,sha,read=[Q[k]for k in ('R','S','D','B','X','T','pack','sha','read')]
def study(q):
    p=q/'arms/terms96.py'
    assert sha(p.read_bytes())=='16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740'
    pair=R['N']['H']['FIX']['load'](str(p))
    cls=pair[0].Loom
    old=cls.finish
    core=inspect.unwrap(old)
    counts=Counter()
    def vary(ep,key,value,fn):
        existed=key in vars(ep)
        v=getattr(ep,key,None)
        setattr(ep,key,value)
        try:assert not fn(),key
        finally:
            if existed:setattr(ep,key,v)
            else:delattr(ep,key)
        counts[key]+=1
    class Recover(Exception):pass
    def other():raise Recover
    def finish(ep,*args,**kwargs):
        signal=getattr(ep,'condition_stop',None)
        if signal and not ep.finished and ep.left()and not ep.process:
            ep.offer_choices=other
            ep.decline_now=lambda *_:True
            def ready():
                try:return core(ep)
                except Recover:return False
            try:
                assert ready()
                counts['immediate']+=1
                for field,value in [
                    ('msg_limit',ep.msg_limit+1),('pending_write',True),('checkout_pending',{'x':{'price'}}),
                    ('checkout_quote_pending',True),('checkout_blocked',''),('order_events',{'event':True}),
                    ('process',[{'when':'order'}]),('choice_due',lambda:True),('is_refuse',lambda *_:False),
                    ('condition_stop',None),('condition_stop',(ep.step-1,*signal[1:])),
                    ('condition_stop',(ep.step,ep.msg_used-1,*signal[2:])),
                    ('condition_stop',(*signal[:2],ep.cart_at+1,signal[-1])),
                    ('condition_stop',(*signal[:3],None))]:
                    vary(ep,field,value,ready)
                assert ready()
            finally:
                del ep.offer_choices,ep.decline_now
        return old(ep,*args,**kwargs)
    cls.finish=finish
    v=D['unpack'](J/'limits-Codex.json.xz')['stress']
    for tag in ('paid','missing','increase','quote-approve'):
        seen=0
        for k,c in R['cases']().items():
            if c['policy']!=tag or c['route']!='direct'or c['shape']!='kit':continue
            t=D['M']['visit'](R['visit'],pair,c)
            assert t==v['guard96'].get(k,v['base95'][k])
            seen+=1
        assert seen==8
    cls.finish=old
    original=cls.block_reason
    def current(ep):
        result=original(ep)
        if result=='Conditional payment not verified':
            counts['current']+=1
            turn,step,why=ep.turn_block
            for alt in (None,(turn-1,step,why),(turn,step-1,why),(turn,step,'Payment withheld')):
                vary(ep,'turn_block',alt,lambda:original(ep))
        return result
    cls.block_reason=current
    outdoor=D['unpack'](J/'full-Codex.json.xz')['outdoor']
    for tag in ('quoted','agree','approve'):
        for diff in (-1,0):
            r=S['W']['play'](pair,3,'pay',diff,0,tag)
            assert r==outdoor[tag+'/lines3/pay/delta'+str(diff)+'/fee0']
    assert counts['current']and counts['immediate']==32
    return counts
if __name__=='__main__':
    r=study(Path(sys.argv[1]))
    print(r)
    (J/'guards-Codex.json').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
