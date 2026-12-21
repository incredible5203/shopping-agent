"""Generate disposable variants without modifying the v98 implementation or numbered program."""
from pathlib import Path
import runpy,sys,ast,io,json,tokenize
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v98-build'
P=A/'v98-plan'
I=runpy.run_path(str(B/'implement-Codex.py'))
X=runpy.run_path(str(P/'experiment-Codex.py'))
G,D,H,pack,sha,read=[X[k]for k in ('G','D','H','pack','sha','read')]
rename={'_rxall':'_a','_rspl':'_r','_esc':'_e','_sub':'_u'}
def compact(s):
    def rewrite(source,table):
        return tokenize.untokenize(t._replace(string=table[t.string])if t.type==tokenize.NAME and t.string in table else t for t in tokenize.tokenize(io.BytesIO(source).readline))
    tree=ast.parse(s)
    assert not {t.string for t in tokenize.tokenize(io.BytesIO(s).readline)}&set(rename.values())
    short=rewrite(s,rename)
    assert rewrite(short,{v:k for k,v in rename.items()})==s
    reverse={v:k for k,v in rename.items()}
    new=ast.parse(short)
    for n in ast.walk(new):
        if isinstance(n,ast.Name)and n.id in reverse:
            assert isinstance(n.ctx,ast.Load)
            n.id=reverse[n.id]
        if isinstance(n,ast.alias)and n.asname in reverse:n.asname=reverse[n.asname]
    assert ast.dump(new)==ast.dump(tree)
    return short.decode()
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def variants(source):
    assert sha(source)==I['PIN']
    s=compact(source)
    def quote(t,both=True):
        a='            if not literal and _s('
        rule=r"""            printed=direct and topic and asking and not(events or self.process)and _ga(self,'delivery_turn',-1)==turn-1 and full(imprint+r'\. i (approve (this|my) order|separately approve payment)\. (please|you may) pay now',instruction)
"""
        t=once(t,a,rule+'            if not(literal or printed)and _s(')
        return once(t,'held=self.reply_holds(words)','held=not printed and self.reply_holds(words)')if both else t
    def fixed(t):
        marker="            elif eligible and active and(p:=_ga(self,'cart_rule',None))and p[0]==turn-1:\n"
        extra=r"""                fixed=fixed or p[1]and full(r'pay for the items already there\. do not add anything|use only the items in (the|my) (basket|cart)\. do not put anything else in it',instruction)
"""
        return once(t,marker,marker+extra)
    def price(t,pause=False):
        a='                if fixed or edit or pause or self.same_instruction(instruction)'
        line="""                if p[1]and(m:=full(yes_cap,instruction)):
                    self.pay_term=min(active,(int(m[2]),m[1]in('under','less than')),key=lambda z:(z[0],not z[1]))
"""
        if pause:line+='                    self.cart_pause=True\n'
        return once(t,a,line+a)
    def sticky(t):
        a="elif _ga(self,'cart_pause',0)and not(literal or "
        return once(t,a,a+"full(yes_cap,instruction)or ")
    both=quote(fixed(s))
    narrow=price(quote(fixed(s),False))
    def advance(t):return once(t,'                if p[1]and(m:=full(yes_cap,instruction)):\n','                if p[1]and(m:=full(yes_cap,instruction)):\n                    self.cart_rule=turn,True\n')
    carry=advance(narrow)
    return dict(base98=source.decode(),rename=s,scan=quote(s,False),quote=quote(s),fixed=fixed(s),price=price(s),
                coupled=price(s,True),sticky=sticky(s),pair=both,joint=price(both),narrow=narrow,carry=carry,link=advance(price(s)))
def build(q,source):
    out={}
    (q/'arms').mkdir(parents=True,exist_ok=True)
    for name,s in variants(source.read_bytes()).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        info=out[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        print(name,len(raw),flush=True)
        assert info['room']>=0
        path=q/f'arms/{name}.py'
        if path.exists():assert path.read_bytes()==raw
        else:path.write_bytes(raw)
    (q/'meta.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    return out
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else I['F']/'agent_v98.py')
