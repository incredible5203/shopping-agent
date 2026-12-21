"""Second intervention. Preserve named delivery provenance across the receipt projection."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
once=T['once']
def revised(n):
    assert n in ('named','joint','fresh','joined')
    s=T['build'](dict(named='fee',joint='both',fresh='end',joined='all')[n])
    if n!='fresh':
        spot='            self.payment_receipt=receipt\n            if session or not write:'
        s=once(s,spot,"""            self.payment_receipt=receipt
            if not write:
                delivery=[v for k,v in body.items()if _words(k)in('shipping fee','delivery fee')]
                self.free_seen=receipt if len(delivery)==1 and type(delivery[0])is int and delivery[0]==0 and fees==[0]else None
            if session or not write:""")
        s=once(s,"or len(delivery)!=1 or type(delivery[0])is not int or delivery[0]!=0 or self.cart_charges(view)!=[0]:return'Payment withheld'",
              "or not(view is self.payment_receipt and view is getattr(self,'free_seen',None)or len(delivery)==1 and type(delivery[0])is int and delivery[0]==0 and self.cart_charges(view)==[0]):return'Payment withheld'")
    if n in ('fresh','joined'):
        s=once(s,"            self.held_call=self.checkout_blocked=''\n            before=len(calls)==1","            self.held_call=''\n            self.turn_block=None\n            before=len(calls)==1")
        s=once(s,"                self.checkout_blocked=hold\n","                self.checkout_blocked=hold\n                self.turn_block=self.loop_calls,self.step,hold\n")
        s=once(s,"self.cap_stop(self.held_call or self.checkout_blocked)","self.cap_stop(self.held_call or self.block_reason())")
        s=once(s,"(self.held_call or getattr(self,'checkout_blocked',''))=='Conditional payment not verified'","(self.held_call or self.block_reason())=='Conditional payment not verified'")
        s=once(s,"    def cap_stop(self,why):","""    def block_reason(self):
        if(b:=getattr(self,'turn_block',None))and b==(self.loop_calls,self.step,self.checkout_blocked):return b[2]
    def cap_stop(self,why):""")
    compile(s,'scratch.py','exec')
    assert len(s.encode())<900000
    return s
if __name__=='__main__':
    q=Path(sys.argv[1])
    table=T['read'](J/'sources-Codex.json')
    for n in ('named','joint','fresh','joined'):
        s=revised(n)
        table[n]=T['meta'](s)
        (q/'arms'/(n+'.py')).write_text(s)
        print(n,table[n]['bytes'],flush=True)
    (J/'revised-Codex.json').write_text(json.dumps(table,sort_keys=True,indent=1)+'\n')
