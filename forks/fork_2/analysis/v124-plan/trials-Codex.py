"""Reversible offline trials against the frozen train v123."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
J=K.parent/'v123-build'
P=K.parent/'v123-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
T=runpy.run_path(str(P/'trials-Codex.py'))['T']
PIN=I['PIN']
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
shared={
 'at_limit':'self.msg_used>=self.msg_limit',
 'settling':'self.checkout_pending or self.checkout_quote_pending',
 'writing':'self.pending_write or self.env.kept',
 'signed_order':"_f(ORDER_HEAD+self.order_pattern()+SIGN_TAIL,' '.join(self.request.lower().split()))",
 'pay_cap':"_ga(self,'pay_term',None)",
 'cart_op':"self.role('cart')"}
def compact(s):
    anchor='    def clean_request(self)'
    code='';v=s
    for name,q in shared.items():
        assert name+'('not in s and s.count(q)>=2
        code+=f'    def {name}(self):return {q}\n'
        v=v.replace(q,'self.'+name+'()')
    v=once(v,anchor,code+anchor)
    r=once(v,code,'')
    for name,q in shared.items():r=r.replace('self.'+name+'()',q)
    assert r==s
    return v
def reserve(s):
    return once(s,r'i must sign off first)\.?',r'i must sign off first)(\. do not (pay|check out) if the (cost|total) exceeds [0-9]{1,9} us cents)?\.?')
def retain(s):
    return once(s,'                self.checkout_terms=txt',r"""                if affirmative and src and lim and not self.pay_term and fm(r'yes,? go ahead|i approve(\. you may pay now| and authorize payment| the order)?',msg):self.pay_term=lim
                self.checkout_terms=txt""")
def assent(s):
    return once(s,"or yes and(not tp or qry.startswith('any ')):self.mandate=ban","or yes and(not tp or qry.startswith('any '))and not(src and au and lim and msg==YES and self.signed_order()):self.mandate=ban")
def scope(s):
    return once(s,"if _f(r'i approve [\\w -]+[.!] '+PAY_VETO,",r"if _f(r'i approve (only [\w -]+|[\w -]+, not the (order|purchase))[.!]?|i approve [\w -]+[.!] '+PAY_VETO,")
def finish(s):
    return once(s,"and (self.reply_failed or _f(r'(?:not yet|i am still deciding",r"and (self.reply_failed or self.reply_holds(self.shopper_words[-1])or _f(r'(?:not yet|i am still deciding")
def explicit(s):
    return once(s,"explicit=explicit or _s(","explicit=explicit or self.signed_order()or _s(")
def prior(s):
    return once(s,"            req=self.clean_request()\n            tp=fm(", """            if lim and not(ask or self.pay_term)and msg=='no preference'and self.signed_order():self.pay_term=lim
            req=self.clean_request()
            tp=fm(""")
def restrict(s):
    return once(s,r"only [\w -]+|[\w -]+, not the",r"only (the )?(?!.*\b(order|payment|purchase|checkout)\b)[\w -]+|[\w -]+, not the")
def build(path,q):
    b=path.read_bytes()
    assert I['sha'](b)==PIN
    base=b.decode()
    share=compact(base)
    r=reserve(share)
    pair=retain(r)
    joint=assent(pair)
    combined=scope(joint)
    results=dict(base=base,share=share,reserve=r,retain=retain(share),assent=assent(share),scope=scope(share),
        pair=pair,joint=joint,partial=combined,fast=finish(combined),
        explicit=explicit(finish(combined)),prior=prior(finish(combined)),combined=restrict(prior(explicit(finish(combined)))))
    m={}
    (q/'arms').mkdir(parents=True,exist_ok=True)
    for name,v in results.items():
        data=v.encode()
        compile(data,name,'exec')
        m[name]=dict(bytes=len(data),sha256=I['sha'](data),room=899999-len(data))
        print(name,len(data),flush=True)
        (q/'arms'/(name+'.py')).write_bytes(data)
    (q/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
    return m
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
