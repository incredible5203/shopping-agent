"""Generate disposable programs from the numbered v116. Keep negative scope separate from permission."""
from pathlib import Path
import runpy,sys,ast,json
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v116-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
F,sha=I['F'],I['sha']
one=runpy.run_path(str(J.parent/'v114-plan/trials-Codex.py'))['one']
freeze='4df5077f8f30423d0b96797180e2dbb76bb1a3df'
shared={'PROOF':'proof_required','ALNUM':'[a-z0-9]+','CONFIRMED':'confirmed'}
def factor(s):
    function=runpy.run_path(str(J.parent/'v116-plan/trials-Codex.py'))['compact']
    function.__globals__['shared']=shared
    return function(s)
def compact(s):
    anchor="            if src and ban=='stop'and self.cancelled_order and fm(cx,msg)"
    pos=s.index("fm(r'''",s.index("if eligible and waiting(tn)and _ga(self,'swap_at'"))
    end=s.index("''',msg)",pos)+3
    pattern=s[pos+3:end]
    out=one(s,pattern,'reported')
    out=one(out,anchor,'            reported='+pattern+'\n'+anchor)
    first,second=[I['method'](ast.parse(x),'note_reply')for x in (s,out)]
    assert not any(isinstance(v,ast.Name)and v.id=='reported'for v in ast.walk(first))
    defn,=[v for v in ast.walk(second)if isinstance(v,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='reported'for k in v.targets)]
    class Inverse(ast.NodeTransformer):
        def visit_Assign(self,n):return None if n is defn else self.generic_visit(n)
        def visit_Name(self,n):return defn.value if n.id=='reported'else n
    assert ast.dump(Inverse().visit(second))==ast.dump(first)
    return out
def trial(s,features):
    before=r'(?:(?:told|asked) me to|(?:thinks?|says?|said) (?:that )?(?:i|we|you) should|asked if you can) (?:pay|check out|place the order)(?: now)?'
    verbs=r'(?:(?:told|asked|advised|wants?) (?:me|us) to|(?:thinks?|says?|said|suggested)[:,]? (?:that )?(?:i|we|you)(?: should)?|asked if you can)(?: not)? (?:pay|check out|place the order)(?: now)?'
    suffix=r'(?:\. (?:i do not (?:approve|authorize payment)|only if [\w -]+|wait until [\w -]+))?'
    if 'wide'in features:s=one(s,before,r'(?:told|asked|advised|wants?|thinks?|says?|said|suggested)\b.*')
    elif 'verbs'in features or 'suffix'in features:
        s=one(s,before,(verbs if 'verbs'in features else before)+(suffix if 'suffix'in features else ''))
    if 'neutral'in features:
        s=one(s,"(not msg or fm(r'(?:please )?wait for my","(not msg or fm(reported,msg)or fm(r'(?:please )?wait for my")
        s=one(s,"|thanks for checking',msg)","|(?:thanks|thank you)(?: for checking)?',msg)")
    revision="_ga(self,'grant_note',(0,None))[1]==self.cart_at and not _ga(self,'resumed_at',0)"
    if 'any'in features:s=one(s,revision,"not _ga(self,'resumed_at',0)")
    elif 'revoke'in features:s=one(s,revision,"_ga(self,'grant_note',None)and not _ga(self,'resumed_at',0)")
    if 'spacing'in features:
        a=r'cancel(?: please)?[.! ]*$",txt,_i)'
        s=one(s,a,a.replace(',txt,',',msg if fm(cx,msg)else txt,'))
    if 'recent'in features:
        a="            if not(lit or printed)and _s("
        s=one(s,a,"            recent=_ga(self,'grant_note',(-1,))[0]==tn-1\n"+a)
        s=one(s,revision,"(recent or "+revision.replace(' and not',')and not'))
        if 'spacing'in features:s=one(s,'msg if fm(cx,msg)else txt','msg if recent and fm(cx,msg)else txt')
    return s
variants={'compact':'','revoke':'revoke','any':'any','verbs':'verbs','suffix':'suffix','neutral':'neutral',
          'wide':'wide neutral revoke','words':'verbs suffix','both':'verbs suffix neutral',
          'guard':'revoke neutral','spacing':'spacing','coupled':'verbs suffix neutral revoke',
          'joined':'verbs suffix neutral revoke spacing',
          'recent':'recent','bounded':'verbs suffix neutral recent spacing'}
def sources():
    path=F/'agent_v116.py'
    s=path.read_text()
    assert sha(s.encode())==I['PIN']and path.read_bytes()==I['git']('show',freeze+':'+str(path))
    yield 'base',s
    yield 'base110',(F/'agent_v110.py').read_text()
    f=factor(s)
    yield 'factor',f
    t=compact(f)
    for k,ops in variants.items():yield k,trial(t,ops.split())
def main(q,choice=None):
    records={}
    (q/'arms').mkdir(exist_ok=True,parents=True)
    programs=dict(sources())
    if choice:programs['selected']=programs[choice]
    for name,s in programs.items():
        b=s.encode()
        compile(s,'agent.py','exec')
        (q/f'arms/{name}.py').write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(name,len(b),flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),*sys.argv[2:])
