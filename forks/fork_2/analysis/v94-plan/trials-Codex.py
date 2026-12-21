"""Separate cost, fixed contents and edit-only permission after a verified first answer."""
from pathlib import Path
import ast,sys,json,runpy
F=Path('forks/fork_2')
J=F/'analysis/v94-plan'
S=runpy.run_path(str(J.parent/'v93-plan/trials-Codex.py'))
once,meta=S['once'],S['meta']
base=(F/'agent_v93.py').read_text()
pin='e8c0894680d649aa424eebbe171a8e832c500e3499890788caaf020ae27bf314'
assert __debug__ and meta(base)==dict(bytes=899735,room=264,sha256=pin)and base==S['build']('guard93')
decl='from re import fullmatch as _full\n'
def compact(s):
    assert s.count('re.fullmatch(')==91 and '_full'not in s
    return once(s.replace('re.fullmatch(','_full('),'import re\n','import re\n'+decl)
def expand(s):return once(s,decl,'').replace('_full(','re.fullmatch(')
current=r"full(r'(please |you may )pay for the current contents( now)?\. leave (the|my) (cart|basket) alone',instruction)"
anchor=S['anchor']
def change(s,n):
    if n=='shared':return s
    if n=='blanket':
        return once(s,anchor,'            if active and not self.pay_term:self.pay_term=active\n'+anchor)
    if n=='previous':
        return once(s,anchor,"            if turn>1 and active and 'pay'in instruction:self.cart_pause=True\n"+anchor)
    if n=='exact':
        return once(once(s,S['pause'],S['pause']+'                self.kept=instruction\n'),anchor,"            elif turn==2 and direct and topic and not events and hasattr(self,'kept')and instruction in(self.kept,'you may pay now'):self.cart_pause,self.pay_term=True,active\n"+anchor)
    s=once(s,S['guard'],'            eligible=direct and topic and not events\n            fixed=eligible and '+current+'\n'+S['guard'].replace('direct and topic and not(self.process or events)and '+current,'not self.process and fixed '))
    block=r"""                self.cart_rule=turn,True
            elif eligible and active and(p:=getattr(self,'cart_rule',None))and p[0]==turn-1:
                edit=full(r'(please|you may) (edit|change) (my|the) (cart|basket) (only|and pay now)',instruction)
                if fixed or edit or self.same_instruction(instruction)or full(r'(please|you may) pay( now)?|i approve|go ahead',instruction):
                    self.cart_rule=turn,bool(fixed or p[1]and not edit)
"""
    if n=='adjacent':n='abc'
    else:
        where="        if self.reply_failed and getattr(self,'label_at',-1)==turn-1"
        s=once(s,where,"        if self.reply_failed and(p:=getattr(self,'cart_rule',None))and p[0]==turn-1:self.cart_rule=turn,p[1]\n"+where)
    if 'a'in n:block+='                    if self.cart_rule[1]:self.cart_pause=True\n'
    if 'b'in n:block+='                    if edit and edit[5]==\'only\':self.delivery_turn,self.delivery_term=turn,active\n'
    if 'c'in n:block+='                    self.pay_term=active\n'
    return once(s,anchor,block+anchor)
names='base93 shared A B C AB AC BC adjacent scope94 blanket previous exact'.split()
def build(name):
    assert name in names
    return base if name=='base93'else change(compact(base),'abc'if name=='scope94'else name.lower())
def proof():
    original=ast.parse(base)
    tree=ast.parse(compact(base))
    i,=[k for k,t in enumerate(tree.body)if isinstance(t,ast.ImportFrom)and ast.unparse(t)==decl.strip()]
    tree.body.pop(i)
    assert not any(isinstance(t,ast.Name)and t.id=='re'and not isinstance(t.ctx,ast.Load)or
      isinstance(t,ast.arg)and t.arg=='re'or isinstance(t,ast.Attribute)and t.attr=='fullmatch'and not isinstance(t.ctx,ast.Load)for t in ast.walk(original))
    class Restore(ast.NodeTransformer):
        count=0
        def visit_Call(self,n):
            if isinstance(n.func,ast.Name)and n.func.id=='_full':
                n.func=ast.parse('re.fullmatch',mode='eval').body
                self.count+=1
            return self.generic_visit(n)
    rev=Restore()
    assert ast.dump(rev.visit(tree))==ast.dump(original)and rev.count==91
    for name in names[1:]:
        s=build(name)
        original=change(base,'abc'if name=='scope94'else name.lower())
        assert meta(s)['room']>=0 and expand(s)==original and compact(original)==s
        compile(s,name,'exec')
    return dict(calls=rev.count,raw=meta(change(base,'abc')),programs={n:meta(build(n))for n in names})
if __name__=='__main__':
    data=proof()
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        path=q/'sources.json'
        sources=json.loads(path.read_bytes())
        sources['trials'].update(data['programs'])
        for n in names:(q/f'arms/{n}.py').write_text(build(n))
        path.write_text(json.dumps(sources,sort_keys=True))
    print(json.dumps(data,sort_keys=True,indent=1))
