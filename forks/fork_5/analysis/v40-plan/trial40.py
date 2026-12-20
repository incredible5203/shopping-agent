"""Read the frozen control and make disposable variants. No writes to the miner."""
import sys, ast, re, json, csv, lzma, hashlib
from pathlib import Path
from functools import lru_cache
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
H=HERE.parent/'v39'
Q=HERE.parent/'v39-plan'
S=Q/'after-v38'
A=F/'agent_v39.py'
sys.path.insert(0,str(H))
import build39 as rel
from unittest.mock import patch
BASE=rel.source('agent_v39.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v39.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,x,y):
    assert s.count(x)==1,x
    return s.replace(x,y)
def layout(s):
    i,j=s.index('class CartLines:'),s.index('class CartFit:')
    return s[:i]+re.sub('^        ','      ',s[i:j],flags=re.M)+s[j:]
@lru_cache(None)
def trial(a):
    if a=='B':return BASE
    s=layout(BASE)
    if a=='L':
        return replace(s,'    def message_width(self,number:int)->int:\n','    def message_width(self,number:int)->int:\n        if self.msgs_free()==1 and not self.lists_proved:return 1\n')
    anchor='              if (len(re.findall(r"\\bask me\\b",q))==1 and not re.search('
    if a=='R':
        s=replace(s,anchor,r'''              pref=re.compile(r"(?:^|(?<=[.!?] ))(?:please )?check my ([a-z]+(?: [a-z]+){0,3}?) preference with me(?=[.!?]|$)")
              if len(pref.findall(q))==1 and all(re.fullmatch(
               r"(?:(?:i (?:need|want)|buy|choose|order) (?:one |a |an |the )?(?:cheapest )?(?:suitable |new )?(?:"+re.escape(self.items[0].name.casefold())+r"|one)(?: (?:at )?(?:up to|under) \d+ (?:us cents|cents|dollars))?|my budget is \d+ (?:us cents|cents|dollars)|finish without an order if nothing qualifies|you have (?:\d+ steps(?: and )?)?(?:(?:at most |up to )?(?:one|1) message)?)",v.strip()) for v in pref.sub("",q).split('.') if v.strip()):
                q=pref.sub(r"ask me about \1",q)
'''+anchor)
    if a=='Y':
        s=replace(s,anchor,r'''              q=re.sub(r"\bcheck (?:my |the )?([a-z]+(?: [a-z]+){0,3}?) preference(?: with me)?\b",r"ask me about \1",q)
'''+anchor)
    if 'P' in a or a=='C':
        s=replace(s,anchor,r'''              if not re.search(r"\b(?:ask|you to|my choice|my view|my input|consult|obtain|discuss|message me|reach out|want you|need you)\b",q):
                q=re.sub(r"(?:^|(?<=[.!?] ))(?:please )?check my ([a-z]+(?: [a-z]+){0,3}?) preference with me(?=[.!?]|$)",r"ask me about \1",q)
'''+anchor)
    if a=='C':
        s=replace(s,'|need you)\\b",q):','|need you|messages?|covering|inquire|address|solicit|find out)\\b",re.sub(r"\\b(?:at most|up to) (?:1|one) message(?: to me)?\\b","",q)):')
    if 'G' in a:
        s=replace(s,'too|also|clarify|contact|whether|which|what)','too|also|clarify|contact|whether|which|what|you to|my choice|my view|my input|consult|obtain|discuss|message me|reach out|want you|need you)')
    return s
def setup(directory):
    rel.planning()
    for mod in 'transfer scope store fresh challenge products focus pressure consent width harness semantics'.split():
        sys.modules.pop(mod,None)
    sys.path[:0]=[str(S),str(Q)]
    with patch.object(sys,'argv',['research',str(directory)]):
        import transfer,scope,store
    assert Path(transfer.__file__)==S/'transfer.py' and Path(scope.__file__)==S/'scope.py'
    store.trial=trial
    return transfer,scope,store
def save(name,rows):
    with (HERE/name).open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
def read(name):return json.loads((HERE/name).read_bytes())
def codecheck():
    x=layout(BASE)
    assert ast.dump(ast.parse(BASE))==ast.dump(ast.parse(x))
    from core38 import bytecode
    units=bytecode(*(compile(code,'<agent>','exec',dont_inherit=True) for code in (BASE,x)))
    stages={}
    for arm in ('B','X','L','Y','G','P','GP','C','R'):
        code=trial(arm)
        compile(code,'<agent>','exec',dont_inherit=True)
        assert len(code.encode())+89<900000
        stages[arm]=dict(bytes=len(code.encode()),sha256=sha(code.encode()))
    return dict(units=units,stages=stages)
if __name__=='__main__':
    data=codecheck()
    print(data)
    if '--record' in sys.argv:rel.write('../v40-plan/size.json',data)
    assert read('size.json')==data
