"""Build reversible experiments without writing either agent. Each arm uses the same immutable control."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
J=K.parent/'v122-build'
P=K.parent/'v122-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v121-plan/replay-Codex.py'))
T=R['T']
PIN=I['PIN']
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def compact(s):
    absence='self.checkout_quote_start is None'
    assert s.count(absence)==6
    new=s.replace(absence,'not self.has_quote()')
    q='self.checkout_quote_start is not None'
    anchor='    def checkout_quote_cart(self):'
    helper='    def has_quote(self):return '+q+'\n'
    assert s.count(q)==9 and 'has_quote('not in s
    v=once(new.replace(q,'self.has_quote()'),anchor,helper+anchor)
    assert once(v,helper,'').replace('not self.has_quote()',absence).replace('self.has_quote()',q)==s
    assert new.replace('not self.has_quote()',absence)==s
    return v
def keep(s):
    s=once(s,r'yes,? go ahead|i (?:approve(?:\. please pay now)?',
        r'(yes,?|you can) go ahead|i (?:approve([.,] | and )((please|you may) pay( now)?|authorize payment)|approve')
    return once(s,'(fm(er,msg)or fm(reported,msg)or fm(', '(fm(er,msg)or fm(ship,msg)or fm(reported,msg)or fm(')
def protect(s):
    old="if pc and msg=='please wait'and ban!='stop':self.mandate='hold'"
    return once(s,old,r'''if ban!='stop'and(pc and msg=='please wait'or eligible and fm(r"(should|can|may) i (approve|pay|approve and pay)( now)?\?|i approve[.,] (please )?(wait|hold on|not yet)|i ((still )?need to decide|did(n't| not) give (you )?permission)",msg)):self.mandate='hold';self.pay_term=lim''')
def build(path,q):
    b=path.read_bytes()
    assert I['sha'](b)==PIN
    base=b.decode()
    share=compact(base)
    sticky=once(share,"(channel=='shopper reply'or _s(","(_s(")
    results=dict(base=base,share=share,sticky=sticky,term=keep(share),suspend=protect(share),combined=protect(keep(share)))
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
