"""Disposable experiments on the frozen program. No write to the installed agent."""
from pathlib import Path
import runpy,ast,sys,json,re
K=Path(__file__).resolve().parent
B=K.parent/'v113-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
F=I['F']
sha=I['sha']
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def compact(s):
    literals={'EDIT_ONLY':'(please|you may) (edit|change) (my|the) (cart|basket) only',
              'ORDER_HEAD':'(?:please )?(?:buy|order) ','WAIVE':'i waive my checkout limit',
              'NO_CONSENT':'the current checkout has no required shopper consent',
              'SIGN_OFF':'i need to sign off before you pay','SELF_PAY':'i will pay myself'}
    old=ast.parse(s)
    for (name,value),n in zip(literals.items(),(3,5,4,3,3,5)):
        assert name not in s
        s,count=re.subn(r'(?:(?<!\w)r)?'+re.escape(repr(value)),name,s)
        assert count==n
        for word in ('return','and','or'):
            s=s.replace(word+name,word+' '+name)
        for word in ('in','if','and','or'):
            s=s.replace(name+word,name+' '+word)
    page='\n[Aura read the next pages of this search itself, one step a page'
    assert s.count(repr(page)[1:-1])==4 and 'PAGE_NOTE' not in s
    s=s.replace('return'+repr(page)[:-1],"return f'{PAGE_NOTE}").replace('return f'+repr(page)[:-1],"return f'{PAGE_NOTE}")
    class Undo(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.Constant(literals[n.id]) if n.id in literals else n
        def visit_JoinedStr(self,n):
            n=self.generic_visit(n)
            if isinstance(n.values[0],ast.FormattedValue)and getattr(n.values[0].value,'id',None)=='PAGE_NOTE':
                n.values.pop(0)
                n.values[0].value=page+n.values[0].value
                if len(n.values)==1:return n.values[0]
            return n
    assert ast.dump(Undo().visit(ast.parse(s)))==ast.dump(old)
    literals['PAGE_NOTE']=page
    return one(s,'REFRESH_VETO=', ''.join(k+'='+repr(v)+';' for k,v in literals.items())+'REFRESH_VETO=')
def trial(s,waiver=False,report=False,literal=False,wide=False,swap=False):
    key="and tp and ask and not(ev or self.process)and lim and fm(r'(?:please )?(?:use|select|choose|pick|switch to) the"
    if wide or swap or waiver:
        expr="(lim or _ga(self,'waived_grant',None)==(tn-1,self.cart_at))" if waiver else "(lim or _ga(self,'swap_at',None))" if swap else "True"
        s=one(s,key,key.replace('and lim and','and '+expr+' and'))
    if waiver:
        a="            if changed:self.swap_at=tn,self.cart_at"
        s=one(s,a,"            if pay and ask and not self.process and _ga(self,'waived_swap',None)==(tn-1,self.cart_at):self.waived_grant=tn,self.cart_at\n"+a)
        a="                if pay:self.swap_at=tn,self.cart_at"
        s=one(s,a,"                if msg==WAIVE and _ga(self,'delivery_turn',-1)==tn-1:self.waived_swap=tn,self.cart_at\n"+a)
    if report:
        a="                if pay:self.swap_at=tn,self.cart_at"
        s=one(s,a,a+'''\n                if _ga(self,'delivery_turn',-1)==tn-1 and fm(r'[\\w -]+ (?:said|wrote|asked|suggested) [“"].+[”"]',msg):self.pay_term=lim;self.delivery_turn=tn''')
    if literal:
        a="            if pc and _ga(self,'swap_at',None)==(tn-1,self.cart_at)and _ga(self,'delivery_turn',-1)==tn-1 and(m:=fm("
        b="            if pc and (_ga(self,'grant_note',None)==(tn-1,self.cart_at)or _ga(self,'swap_at',None)==(tn-1,self.cart_at)and _ga(self,'delivery_turn',-1)==tn-1)and(m:=fm("
        s=one(s,a,b)
        s=one(s,"            if changed:self.swap_at=tn,self.cart_at","            if pc and pay:self.grant_note=tn,self.cart_at\n            if changed:self.swap_at=tn,self.cart_at")
        s=one(s,'        if content:\n            self.delivery_turn,self.delivery_term=tn,self.pay_term',"        if content:\n            if _ga(self,'delivery_turn',-1)==tn-1:self.delivery_turn,self.delivery_term=tn,self.pay_term")
        a="                self.pay_term=lim;self.delivery_turn,self.delivery_term=tn,lim\n            if "
        s=one(s,a,"                self.pay_term=lim\n                if _ga(self,'delivery_turn',-1)==tn-1:self.delivery_turn,self.delivery_term=tn,lim\n            if ")
    return s
def factor(s):
    lo=s.index('    def note_reply(')
    hi=s.index('\n    def ',lo+10)
    body=s[lo:hi]
    cond="_ga(self,'delivery_turn',-1)==tn-1"
    action='self.delivery_turn,self.delivery_term=tn,lim'
    assert all(x not in body for x in ('waiting','hold_payment'))
    assert body.count(cond)>=7 and body.count(action)==11
    defs="""        def waiting(turn):return _ga(self,'delivery_turn',-1)==turn-1
        def hold_payment(turn,term):self.delivery_turn,self.delivery_term=turn,term
"""
    edit=one(body.replace(cond,'waiting(tn)').replace(action,'hold_payment(tn,lim)'),'        fm=re.fullmatch',defs+'        fm=re.fullmatch')
    class Undo(ast.NodeTransformer):
        def visit_Expr(self,n):
            if ast.unparse(n)=='hold_payment(tn, lim)':return ast.parse(action).body[0]
            return self.generic_visit(n)
        def visit_Call(self,n):
            if isinstance(n.func,ast.Name) and n.func.id=='waiting':
                assert ast.unparse(n)=='waiting(tn)'
                return ast.parse(cond,mode='eval').body
            return self.generic_visit(n)
    def wrap(t):return 'class Interview:\n'+t
    rev=Undo().visit(ast.parse(wrap(edit.replace(defs,''))))
    assert ast.dump(rev)==ast.dump(ast.parse(wrap(body)))
    return s[:lo]+edit+s[hi:]
def variants():
    s=(F/'agent_v113.py').read_text()
    assert sha(s.encode())==I['PIN']
    yield 'base110',(F/'agent_v110.py').read_text()
    yield 'base',s
    c=compact(s)
    yield 'compact',c
    for name in ('wide','swap','waiver','report','literal','waiver-report','waiver-literal','report-literal','waiver-report-literal'):
        yield name,trial(c,**{v:True for v in name.split('-')})
    yield 'factored',factor(c)
    yield 'selected',factor(trial(c,waiver=True,report=True,literal=True))
def main(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for name,s in variants():
        b=s.encode()
        compile(s,'agent.py','exec')
        (q/f'arms/{name}.py').write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(name,len(b),flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
