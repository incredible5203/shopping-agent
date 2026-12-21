"""Disposable source variants for the frozen v95. Never write into a miner path."""
from pathlib import Path
from functools import lru_cache
import sys,ast,runpy,re,json
J=Path(__file__).resolve().parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v95-build/implement-Codex.py'))
R=runpy.run_path(str(A/'v95-plan/residual-Codex.py'))
D=R['D']
sha,pack,read=I['sha'],D['pack'],I['read']
raw=(F/'agent_v95.py').read_bytes()
assert sha(raw)==I['PIN']==read(F/'agent_v95.json')['artifact']['sha256']
base=raw.decode()
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
@lru_cache(None)
def compact():
    root=ast.parse(base)
    assert not re.search(r'\b_ia\b',base)
    hits=[n for n in ast.walk(root)if isinstance(n,ast.Name)and n.id=='isinstance']
    assert len(hits)==base.count('isinstance(')==570 and all(isinstance(n.ctx,ast.Load)for n in hits)
    assert all(not isinstance(n,ast.arg)or n.arg!='isinstance'for n in ast.walk(root))
    anchor='from src.agent.proxy_client import ProxyClient\n'
    alias='_ia=isinstance\n'
    s=once(base.replace('isinstance(','_ia('),anchor,anchor+alias)
    assert s.replace(alias,'').replace('_ia(','isinstance(')==base
    tree=ast.parse(s)
    k=next(i for i,t in enumerate(tree.body)if isinstance(t,ast.Assign))
    assert ast.dump(tree.body.pop(k))==ast.dump(ast.parse(alias).body[0])
    for n in ast.walk(tree):
        if isinstance(n,ast.Name)and n.id=='_ia':n.id='isinstance'
    assert ast.dump(root)==ast.dump(tree)
    return s
arms=('base95','short','hold','quote','deny','fee','both','reason','loop','end','all')
@lru_cache(None)
def build(a):
    assert a in arms
    if a=='base95':return base
    s=compact()
    code=[]
    guards=[]
    if a in ('quote','hold','both','all'):
        code.append("            if eligible and instruction=='please tell me the total first':self.total_due=True")
        if a!='hold':
            code.append("""            elif getattr(self,'total_due',0)and direct and not events:
                if topic and instruction=='i no longer need the total. please pay now':self.total_due=None
                elif self.cart_seen_at>=self.cart_at and not(self.pending_write or self.checkout_pending or self.checkout_quote_pending)and(label:=self.total_label(self.cart_total()))and text=='The order total is '+label+'. May I place your order?':self.total_due=self.approval_context()""")
        guards.append("        if(due:=getattr(self,'total_due',None))and(due is True or due!=self.approval_context()):return'Payment withheld'")
    if a in ('fee','deny','both','all'):
        code.append("            if eligible and instruction=='yes, if delivery is free':self.free_due=True")
        if a=='deny':guards.append("        if getattr(self,'free_due',0):return'Payment withheld'")
        else:
            guards.append("""        if getattr(self,'free_due',0):
            view=self.cart_payment_view(lines)[0]
            delivery=[v for k,v in(view or{}).items()if _words(k)in('shipping fee','delivery fee')]
            if not view or view is not self.cart_view or self.cart_seen_at<self.cart_at or len(delivery)!=1 or type(delivery[0])is not int or delivery[0]!=0 or self.cart_charges(view)!=[0]:return'Payment withheld'""")
    if code:
        spot='            if self.cart_lines:\n                self.note_exclusions(words)'
        s=once(s,spot,'\n'.join(code)+'\n'+spot)
        spot='        if self.mandate or getattr(self,\'delivery_turn\',-1)==self.msg_used or self.held_grant'
        s=once(s,spot,'\n'.join(guards)+'\n'+spot)
    if a in ('reason','end','all'):
        s=once(s,"self.held_call=='Conditional payment not verified'and getattr(self,'scheduled_cap',0)","(self.held_call or getattr(self,'checkout_blocked',''))=='Conditional payment not verified'and getattr(self,'scheduled_cap',0)")
    if a in ('loop','end','all'):
        s=once(s,"            self.held_call=''\n            before=len(calls)==1", "            self.held_call=self.checkout_blocked=''\n            before=len(calls)==1")
        s=once(s,"if len(calls)==1 and self.cap_stop(self.held_call):","if len(calls)==1 and self.cap_stop(self.held_call or self.checkout_blocked):")
    assert len(s.encode())<900000
    compile(s,'scratch.py','exec')
    return s
def path(q,a):
    p=q/'arms'/(a+'.py')
    assert p.read_bytes()==build(a).encode()
    return p
def load(q,a):return R['N']['H']['FIX']['load'](str(path(q,a)))
def meta(s):return dict(bytes=len(s.encode()),room=899999-len(s.encode()),sha256=sha(s.encode()))
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data={}
    for n in arms:
        s=build(n)
        data[n]=meta(s)
        (q/'arms'/(n+'.py')).write_text(s)
        print(n,data[n]['bytes'],flush=True)
    (J/'sources-Codex.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
