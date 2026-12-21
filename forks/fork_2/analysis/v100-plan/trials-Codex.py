"""Small independent interventions in a scratch directory with a reversible alias change."""
from pathlib import Path
from hashlib import sha256
import ast,io,runpy,sys,json,tokenize
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v99-build'
P=A/'v99-plan'
I=runpy.run_path(str(B/'implement-Codex.py'))
pin=I['PIN']
sha,read=I['sha'],I['read']
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def variants(raw):
    assert sha(raw)==pin and len(raw)==899924
    original=raw.decode()
    table={'_ia':'_b','_fm':'_f'}
    reduced=I['replace_names'](raw,table)
    assert I['replace_names'](reduced,{'_b':'_ia','_f':'_fm'})==raw
    assert b'_b=isinstance\n' in reduced
    s=reduced.decode()
    tree=ast.parse(s)
    for t in ast.walk(tree):
        if isinstance(t,ast.Name)and t.id in table.values():t.id={v:k for k,v in table.items()}[t.id]
        if isinstance(t,ast.alias)and t.asname=='_f':t.asname='_fm'
    assert ast.dump(tree)==ast.dump(ast.parse(raw))
    def price(s,all_turns=False):
        a='                    self.cart_rule=turn,True\n'
        extra='                    self.cart_pause=True\n'if all_turns else '                    if turn==self.msg_limit:self.cart_pause=True\n'
        return once(s,a,a+extra)
    def neutral(s,wide=False):
        a="or pause or self.same_instruction(instruction)and _ga(self,'delivery_turn',-1)==turn-1:"
        b='fixed'if wide else "fixed and instruction.startswith('use only ')"
        return once(s,a,a.replace('self.same_instruction(instruction)','(self.same_instruction(instruction)or '+b+')'))
    def opening(s):
        a="            if eligible and asking and not self.process and (u:=_ga(self,'cart_rule',None))"
        b=r"""            if turn==1 and eligible and asking and not self.process and full(r'(please|you may) (edit|change) (my|the) (cart|basket) only',instruction)and _s(r'\. (wait for my (approval|permission)|i must sign off first)(\. |$)',brief):self.delivery_turn,self.delivery_term=turn,active
"""
        return once(s,a,b+a)
    def conditional(s):
        a='                if p[1]and(m:=full(yes_cap,instruction)):'
        b=r"""                if p[1]and full(r'if (shipping|delivery) is free, (please|you may) (edit|change) (my|the) (cart|basket) and pay now',instruction):
                    self.cart_pause=self.free_due=True
"""
        return once(s,a,b+a)
    joint=neutral(price(s))
    return dict(base99=original,rename=s,price=price(s),sticky=price(s,True),neutral=neutral(s),wide=neutral(s,True),
                opening=opening(s),delivery=conditional(s),pair=joint,reply=opening(joint),shipping=conditional(joint),
                joint=conditional(opening(joint)))
def build(q,source):
    out={}
    (q/'arms').mkdir(parents=True,exist_ok=True)
    for name,s in variants(source.read_bytes()).items():
        raw=s.encode()
        compile(raw,'scratch.py','exec')
        info=out[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        print(name,len(raw),flush=True)
        assert info['room']>=0
        path=q/f'arms/{name}.py'
        if path.exists():assert path.read_bytes()==raw
        else:path.write_bytes(raw)
    (q/'meta.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    return out
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else I['F']/'agent_v99.py')
