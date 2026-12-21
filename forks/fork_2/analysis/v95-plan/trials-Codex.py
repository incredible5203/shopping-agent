"""Generate disposable approval and reply variants only against the verified v94 archive."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,json,re,ast
J=Path(__file__).resolve().parent
F=J.parent.parent
H=J.parent/'v94-build'
D=J.parent/'v94-dependencies'
base=(F/'agent_v94.py').read_text()
pin='a4d6f9f76ed1ce111e801fd548cf30d5f03f83bec8e4e0fbf44269afbd4e57cc'
sha=lambda b:sha256(b).hexdigest()
read=lambda p:json.loads(p.read_bytes())
assert sha(base.encode())==pin==read(F/'agent_v94.json')['artifact']['sha256']
names=('base94','compact','opening','wait','disclose','combined','blanket')
def meta(s):return dict(bytes=len(s.encode()),sha256=sha(s.encode()),room=899999-len(s.encode()))
@lru_cache(None)
def compact():
    tree=ast.parse(base)
    sites=[n for n in ast.walk(tree)if isinstance(n,ast.Attribute)and n.attr=='I'and isinstance(n.value,ast.Name)and n.value.id=='re']
    assert len(sites)==len(re.findall(r'\bre\.I\b',base))and not re.search(r'\b_i\b',base)
    assert all(isinstance(n.ctx,ast.Load)for n in sites)
    code=re.sub(r'\bre\.I\b','_i',base).replace('\nimport re\n','\nimport re\nfrom re import I as _i\n')
    assert re.sub(r'\b_i\b','re.I',code.replace('from re import I as _i\n',''))==base
    changed=ast.parse(code)
    imp,=[t for t in changed.body if isinstance(t,ast.ImportFrom)and t.names[0].asname=='_i']
    changed.body.remove(imp)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.parse('re.I',mode='eval').body if n.id=='_i'else n
    assert ast.dump(Expand().visit(changed))==ast.dump(tree)
    return code,len(sites)
@lru_cache(None)
def build(arm):
    assert arm in names
    if arm=='base94':return base
    src=compact()[0]
    edits=[]
    if arm in ('opening','combined','blanket'):
        edits.extend([('def request_scope(self,priced=False):','def request_scope(self,priced=False,opening=False):'),
            ("if priced and getattr(self,'price_hold',0)and s.startswith","if (opening or priced and getattr(self,'price_hold',0))and s.startswith"),
            ("if banned and(not plan or single)and self.request_scope()=='hold':","if banned and(not plan or single)and self.request_scope(opening=single)=='hold':")])
    if arm in ('wait','disclose','combined','blanket'):
        waits=['please wait']
        if arm in ('wait','combined','blanket'):waits[0]+='(?: for my (?:approval|permission))?'
        if arm in ('disclose','combined','blanket'):waits.append('please tell me the total first')
        if arm=='blanket':waits+=['yes, if delivery is free','please pay now','go ahead','i approve']
        edits.extend([("                if fixed or edit or self.same_instruction(instruction)or full(r'please wait|",
                      "                pause=full(r'"+"|".join(waits)+"',instruction)\n                if fixed or edit or pause or self.same_instruction(instruction)or full(r'"),
                      ("or instruction=='please wait'or self.same_instruction(instruction)and","or pause or self.same_instruction(instruction)and")])
    for old,new in edits:
        assert src.count(old)==1 and new not in src,old
        src=src.replace(old,new)
    revert=src
    for old,new in reversed(edits):revert=revert.replace(new,old)
    assert revert==compact()[0]
    assert len(src.encode())<900000
    compile(src,'trial.py','exec')
    return src
def prepare(q):
    assert all((F/p).read_text()==base for p in ('agent.py','dist/agent.py'))
    (q/'arms').mkdir(parents=True,exist_ok=True)
    for n in names:(q/'arms'/f'{n}.py').write_text(build(n))
def report():return dict(aliases=compact()[1],trials={n:meta(build(n))for n in names})
if __name__=='__main__':
    if sys.argv[1]=='--check':assert report()==read(J/'sources-Codex.json')
    else:
        prepare(Path(sys.argv[1]))
        print(json.dumps(report(),indent=1,sort_keys=True))
