"""Produce offline arms only. Reverse shared literals and verify syntax outside note_reply."""
from pathlib import Path
import runpy,sys,ast,tokenize,re,json,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v115-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
F,sha=I['F'],I['sha']
one=runpy.run_path(str(J.parent/'v114-plan/trials-Codex.py'))['one']
freeze='20ec678181a0b121d303dc47f3e7e018d2e7a0f5'
shared={'PROPS':'properties','FUNC':'function','CART_NOW':'\nCart now: ','NO_RUN':'Not run yet. ','ASK_HEAD':'\n\nREQUEST:\n'}
def compact(s):
    original=ast.parse(s)
    assert not any(isinstance(n,ast.Name)and n.id in shared for n in ast.walk(original))
    lines=s.splitlines(True)
    edits=[]
    names={v:k for k,v in shared.items()}
    for t in tokenize.generate_tokens(io.StringIO(s).readline):
        if t.type!=tokenize.STRING or t.string[:1]!="'"or t.start[0]!=t.end[0]:continue
        value=ast.literal_eval(t.string)
        if value in names:
            i,j=t.start
            end=t.end[1]
            name=names[value]
            if j and (t.line[j-1].isalnum()or t.line[j-1]=='_'):name=' '+name
            if t.line[end:end+1].isalnum()or t.line[end:end+1]=='_':name+=' '
            edits.append([i-1,j,end,name])
    for i,j,end,name in reversed(edits):lines[i]=lines[i][:j]+name+lines[i][end:]
    p=lines.index('_ga=getattr\n')+1
    lines.insert(p,''.join(k+'='+repr(v)+'\n'for k,v in shared.items()))
    compacted=''.join(lines)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.Constant(shared[n.id])if n.id in shared else n
    tree=ast.parse(compacted)
    tree.body=[n for n in tree.body if not (isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id in shared)]
    assert ast.dump(Expand().visit(tree))==ast.dump(original)
    return compacted
def trial(s,features):
    # Hold a full third-party report only during a live same-revision replacement wait.
    if 'indirect'in features:
        old=r"""[\w -]+ (?:said|wrote|asked|suggested)[:,]? (?:[“"].+[”"]|[‘'].+[’'])"""
        extra=r"""(?:my|our|the|an?) [\w -]+ (?:(?:told|asked) me to|(?:thinks?|says?|said) (?:that )?(?:i|we|you) should|asked if you can) (?:pay|check out|place the order)(?: now)?"""
        s=one(s,old,old+'|'+extra)
    if 'cart'in features:
        a="            if changed:self.swap_at=tn,self.cart_at"
        rule="eligible and self.cancelled_order and fm(cx,msg)"
        if 'order'in features:rule+="and not msg.endswith('checkout')"
        if 'grant'in features:rule+="and _ga(self,'grant_note',(0,None))[1]==self.cart_at"
        if 'resumed'in features:rule+=" and not _ga(self,'resumed_at',0)"
        s=one(s,a,'            if '+rule+':self.cart_pause=True\n'+a)
    if 'neutral'in features:
        a="elif _ga(self,'cart_pause',0)and not(lit or self.same_instruction(msg)"
        s=one(s,a,a+"or self.cancelled_order and (not msg or fm(r'(?:please )?wait for my (?:approval|permission|consent)|thanks for checking',msg))")
    return s
variants={'compact':'','indirect':'indirect','broad':'cart','order':'cart order','grant':'cart order grant',
          'narrow':'cart order grant resumed','neutral':'neutral','paired':'cart order grant indirect',
          'active':'cart order grant neutral','combined':'cart order grant neutral indirect',
          'limited':'cart order grant resumed neutral indirect'}
def sources():
    path=F/'agent_v115.py'
    s=path.read_text()
    assert sha(s.encode())==I['PIN']and path.read_bytes()==I['git']('show',freeze+':'+str(path))
    yield 'base',s
    yield 'base110',(F/'agent_v110.py').read_text()
    t=compact(s)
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
