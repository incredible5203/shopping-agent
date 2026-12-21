"""Build disposable alternatives from the numbered v92 source. No installation."""
from pathlib import Path
from hashlib import sha256
import sys,json,ast
J=Path(__file__).resolve().parent
F=Path('forks/fork_2')
base=(F/'agent_v92.py').read_text()
pin='70071c96a756b067338fc9e318a4d62bc0edf5850b05f415f0e3b5b5fd528514'
def meta(s):
    b=s.encode()
    return dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
assert __debug__ and meta(base)==dict(bytes=899911,room=88,sha256=pin)
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
decl='from re import search as _scan\n'
def compact(s):
    assert '_scan'not in s and s.count('re.search(')==236
    return once(s.replace('re.search(','_scan('),'import re\n','import re\n'+decl)
def expand(s):return once(s,decl,'').replace('_scan(','re.search(')
anchor='            if self.cart_lines:\n                self.note_exclusions(words)'
guard=r"""            if turn==1 and direct and topic and not(self.process or events)and full(r'(please |you may )pay for the current contents( now)?\. leave (the|my) (cart|basket) alone',instruction)and(m:=full(r'(?:please )?(?:buy|order) '+Runtime.order_pattern(self)+r'\. (?:wait for my (?:permission|approval)|i must sign off first)((?:\. do not (?:pay|check out) if the (?:cost|total) (?:exceeds|is at least) [0-9]{1,9} us cents){1,2})(?:\. '+self.recipient+r')?\. leave (the|my) (cart|basket) alone(?:\. '+self.recipient+r')?',brief)):
"""
pause="                self.cart_pause=True\n"
price=r"""                self.pay_term=min(((int(n),op=='is at least')for op,n in re.findall(r'(exceeds|is at least) ([0-9]{1,9}) us cents',m[1])),key=lambda z:(z[0],not z[1]))
"""
names='base92 shared edit price suffix guard93'.split()
def apply(s,n):
    if n=='shared':return s
    if n=='suffix':
        r=guard.split('and(m:=')[0]+r"and full(r'.*\. leave (the|my) (cart|basket) alone',brief):"+'\n'+pause
    else:r=guard+(''if n=='price'else pause)+(''if n=='edit'else price)
    return once(s,anchor,r+anchor)
def build(name):
    assert name in names
    if name=='base92':return base
    return apply(compact(base),name)
def proof():
    # All replacements are direct calls to the standard module. Only this one imported binding is new.
    original=ast.parse(base)
    tree=ast.parse(compact(base))
    i,=[k for k,t in enumerate(tree.body)if isinstance(t,ast.ImportFrom)and t.module=='re']
    assert ast.unparse(tree.body.pop(i))==decl.strip()
    nodes=list(ast.walk(original))
    assert [ast.unparse(t)for t in nodes if isinstance(t,ast.Import)and any((x.asname or x.name)=='re'for x in t.names)]==['import re']
    assert not any(isinstance(t,ast.Name)and t.id=='re'and not isinstance(t.ctx,ast.Load)or
      isinstance(t,ast.arg)and t.arg=='re'or isinstance(t,ast.Attribute)and t.attr=='search'and not isinstance(t.ctx,ast.Load)for t in nodes)
    class Restore(ast.NodeTransformer):
        count=0
        def visit_Call(self,n):
            if isinstance(n.func,ast.Name)and n.func.id=='_scan':
                n.func=ast.parse('re.search',mode='eval').body
                self.count+=1
            return self.generic_visit(n)
    rev=Restore()
    assert ast.dump(rev.visit(tree))==ast.dump(original)and rev.count==236
    for name in names[1:]:
        s=build(name)
        assert meta(s)['room']>=0 and expand(s)==apply(base,name)and compact(apply(base,name))==s
        compile(s,name,'exec')
    return dict(calls=rev.count,raw=meta(apply(base,'guard93')),programs={n:meta(build(n))for n in names})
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
