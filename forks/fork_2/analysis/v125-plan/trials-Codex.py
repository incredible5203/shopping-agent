"""Reversible controls and intervention arms. Never change the working source."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
A=K.parent
N=A/'v124-plan'
V=runpy.run_path(str(N/'evidence-Codex.py'))
T=runpy.run_path(str(N/'trials-Codex.py'))
PIN=V['chosen']
once=T['once']
shared={'dept':'self.category_key()','one':'_n(self.items)==1','form':'self.value_template()','slots':'self.item_numbers()'}
def compact(s):
    v=s
    h=''
    for key,expr in shared.items():
        assert 'self.'+key+'('not in s and 'def '+key+'('not in s
        assert s.count(expr)=={'dept':67,'one':27,'form':25,'slots':31}[key]
        v=v.replace(expr,'self.'+key+'()')
        h+=f'    def {key}(self):return {expr}\n'
    anchor='    def at_limit(self)'
    v=once(v,anchor,h+anchor)
    original=once(v,h,'')
    for key,expr in shared.items():original=original.replace('self.'+key+'()',expr)
    assert original==s
    return v
context="eligible and waiting(tn)and _ga(self,'swap_at',(0,None))[1]==self.cart_at"
point='        if changed:self.swap_at=tn,self.cart_at'
def insert(s,change):
    return once(s,point,change+'\n'+point)
def reserve(s,mode):
    # All predicates are additional restrictions only. Existing release decisions remain downstream.
    head='        if '+context+' and lim:\n'
    if mode=='blind':return insert(s,head+'            self.pay_term=lim;self.delivery_turn=tn')
    grant=r"""fm(r'((please wait[.,] )?i approve([.,!] | and ))?((please|you may) pay( now)?|authorize (payment|checkout))(\. when will it arrive\?)?|i approve|yes(,? (go ahead|proceed|please pay))?|(you can )?go ahead( and pay)?|how soon can it arrive\? you may pay now|i confirm\. please complete checkout|please (check out|place my order( now)?)',msg)"""
    hold=r"""fm(r"(before (payment|checkout),? )?(please )?(ask me first|do not pay( just yet)?|wait)|i (have not yet decided|cannot authorize this|approve only the change in \w+|approve[!.] wait|approve [\w -]+[.!] "+PAY_VETO+r")|(can|may|should) i pay( now)?|the label should read .+",msg)"""
    if mode=='focused':return insert(s,head+'            if '+hold+':self.delivery_turn=tn;self.pay_term=lim')
    release=r"""fm(r'i (waive my checkout limit|withdraw my prior condition)([.] .+)?',msg)"""
    line='            if '+grant+':\n                if not self.pay_term:self.pay_term=lim'
    if mode=='retain':return insert(s,head+line)
    extra='            elif not ('+release+'or fm(yc,msg)):self.delivery_turn=tn;self.pay_term=self.pay_term or lim'
    if mode=='pending':line='            if '+grant+':pass'
    return insert(s,head+line+'\n'+extra)
def write(q,arms):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    m={}
    for name,s in arms.items():
        b=s.encode()
        compile(b,name,'exec')
        (q/'arms'/(name+'.py')).write_bytes(b)
        m[name]=dict(bytes=len(b),room=899999-len(b),sha256=V['sha'](b))
        print(name,len(b),flush=True)
    (q/'meta.json').write_bytes(V['pack'](m))
    return m
def build(path,q):
    b=path.read_bytes()
    assert V['sha'](b)==PIN
    base=b.decode()
    share=compact(base)
    return write(q,dict(base=base,share=share,**{k:reserve(share,k)for k in ('blind','focused','retain','pending','combined')}))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
