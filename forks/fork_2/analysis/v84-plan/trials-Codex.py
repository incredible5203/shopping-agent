"""Generate temporary dialogue comparisons. Never modify the installed program."""
from pathlib import Path
from hashlib import sha256
from itertools import combinations
import sys,ast,json
J=Path(__file__).parent
F=J.parent.parent
H=lambda s:sha256(s.encode()).hexdigest()
pin='ab0614a12ebf83b0d9d8e5a787248623e9890369ab667f2f7142ba8988f5fc76'
base=(F/'agent_v83.py').read_text()
assert H(base)==pin and len(base.encode())==899847
def subsets(s):return [''.join(t)for n in range(1,len(s)+1)for t in combinations(s,n)]
flags='psthda'
bits='bkf'
arms=['v83','local','slim',*subsets(flags),*subsets(bits),'grant','silence','block','prefix']
small='card|tag|label'
wide=small+'|box|parcel|plaque'
ink=r'(?:please )?(?:write|print|engrave) "[^"]+" on (?:the |my )?(?:card|tag|label)'
consumers={8070:'b',8064:'k',7984:'f'}
def program(a,share):
    slim=a=='slim'
    if slim:a='pbktda'
    rows=base.splitlines(keepends=True)
    def sub(i,old,new):
        assert rows[i-1].count(old)==1,(i,old)
        rows[i-1]=rows[i-1].replace(old,new)
    def surface(i,old):sub(i,old,old+'|plaque')
    if a=='grant':sub(7982,small,wide)
    if a=='silence':sub(7978,'if not literal and','if \'"\'not in instruction and not literal and')
    if a=='block':sub(8084,rows[8083],'            if self.cancelled_order:self.mandate=\'stop\'\n')
    if a=='prefix':sub(7947,'| tomorrow|','| tomorrow| next .*|')
    if a in ('grant','silence','block','prefix','local'):a=''
    if 'p'in a:surface(7947,'card|tag|parcel|label|box')
    if 't'in a:sub(8079,small,wide)
    if 'h'in a:surface(8084,'box|card|tag|label|parcel')
    if 'd'in a:sub(7947,'| tomorrow|','| tomorrow| next (?:mon|tues|wednes|thurs|fri|satur|sun)day|')
    if 'a'in a:sub(8179,"or full(r'i will pay myself|","or full(r'(?:thanks|thank you)(?: for (?:checking|the information))?|i will pay myself|")
    if share:
        assert slim or not set(bits)&set(a)
        sub(7947,'trait_query,delivery,inscription=', 'trait_query,delivery,inscription,imprint=')
        sub(7947,'\n',",r'"+(ink.replace(small,wide) if slim or 's'in a else ink)+"'\n")
        if not slim:sub(7984,"r'"+ink+"'",'imprint')
        sub(8064,ink,"''' +imprint+r'''".replace(' ',''))
        sub(8070,ink,"'+imprint+r'")
    else:
        for i,b in consumers.items():
            if b in a or 's'in a:sub(i,small,wide)
    return ''.join(rows)
def build(a):
    if a in ('v73','v76','v77','v78','v79','v80','v81','v82','v83'):return (F/f'agent_{a}.py').read_text()
    if a in ('sender','limit','joint'):
        rows=build(flags).splitlines(keepends=True)
        suffix=r'|(?:it|this (?:order|purchase)) is for my'
        if a!='limit':
            old="size) i prefer',s)"
            assert rows[2949].count(old)==1
            rows[2949]=rows[2949].replace(old,"size) i prefer"+suffix+r" [a-z-]+',s)")
        if a!='sender':
            assert rows[2279].count('the recipient likes')==1
            rows[2279]=rows[2279].replace('the recipient likes','the recipient likes'+suffix)
        return ''.join(rows)
    if a=='carry':
        rows=build(flags).splitlines(keepends=True)
        assert rows[2963].strip()=="return''"
        rows[2963]=rows[2963].replace("return''","return scope")
        return ''.join(rows)
    if a in ('trimh','permit'):
        rows=build('slim' if a=='trimh'else flags).splitlines(keepends=True)
        if a=='trimh':rows[8083]=build(flags).splitlines(keepends=True)[8083]
        else:
            assert rows[7981].count(ink)==1
            rows[7981]=rows[7981].replace(ink,ink.replace(small,wide))
        return ''.join(rows)
    assert a in arms
    return program(a,a in ('local','slim')or set(a)<=set(flags))
def proof(a):
    # Restore the shared local to each site and fold constant concatenations.
    class Inline(ast.NodeTransformer):
        count=0
        def visit_Name(self,n):
            if n.id!='imprint':return n
            self.count+=1
            return self.value
        def visit_BinOp(self,n):
            if n.lineno not in consumers or not isinstance(n.op,ast.Add):return self.generic_visit(n)
            self.generic_visit(n)
            if isinstance(n.left,ast.Constant)and isinstance(n.right,ast.Constant):return ast.Constant(n.left.value+n.right.value)
            return n
    def parse(s):
        method,=[n for n in ast.walk(ast.parse(s))if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
        return method
    method=parse(build(a))
    binding,=[n for n in ast.walk(method)if isinstance(n,ast.Assign)and n.lineno==7947]
    assert binding.targets[0].elts.pop().id=='imprint'
    v=Inline()
    v.value=binding.value.elts.pop()
    assert ast.dump(v.visit(method))==ast.dump(parse(program(a,False)))and v.count==(2 if a=='slim'else 3)
    return len(program(a,False).encode())-len(build(a).encode())
def describe(a):
    code=build(a)
    n=len(code.encode())
    assert n<900000,(a,n)
    return dict(bytes=n,room=899999-n,sha256=H(code))
def prepare(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    trials={}
    for arm in ['v73','v76','v77','v78','v79','v80','v81','v82',*arms]:
        trials[arm]=describe(arm)
        (q/'arms'/f'{arm}.py').write_text(build(arm))
    (q/'sources.json').write_text(json.dumps(dict(control=pin,trials=trials),sort_keys=True))
    for a in ('local',flags,'slim'):print(a,trials[a],proof(a))
if __name__=='__main__':prepare(Path(sys.argv[1]))
