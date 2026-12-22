"""Re-evaluate approval authority independently from the truth of a price condition."""
from pathlib import Path
import ast,sys,runpy,tokenize,io,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha,replace=T['read'],T['sha'],T['replace']
def rename(s):
    f,=[n for n in ast.walk(ast.parse(s))if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    assert all(n.id!='phrase'for n in ast.walk(f)if isinstance(n,ast.Name))
    tokens=list(tokenize.generate_tokens(io.StringIO(s).readline))
    slots=[i for i,t in enumerate(tokens)if t.type==tokenize.NAME and t.string=='instruction'and f.lineno<=t.start[0]<=f.end_lineno]
    assert len(slots)==131
    for i in slots:tokens[i]=tokens[i]._replace(string='phrase')
    compact=tokenize.untokenize(tokens)
    tree=ast.parse(compact)
    g,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    for n in ast.walk(g):
        if isinstance(n,ast.Name)and n.id=='phrase':n.id='instruction'
    assert ast.dump(tree)==ast.dump(ast.parse(s))
    return compact
def forms(s):
    old='(?: now| right away)?",instruction)\n                action='
    return replace(s,old,old.replace(')?",',')?(?: (?:if|provided that) (?:the )?(?:total|price|amount due) is .+)?",'))
def terminal(s):
    old="(?: now)?[.!]?',self.checkout_terms.strip(),_i)"
    return replace(s,old,"(?: now| right away)?(?: (?:if|provided that) .+)?[.!]?',self.checkout_terms.strip(),_i)")
def authority(s,deny,ask):
    old="        if not condition:return''\n        for clause in"
    checks=[]
    if deny:checks.append(r"(?:please )?(?:do not|don'?t|never) (?:pay|buy|check out)\b")
    if ask:checks.append(r"(?:can|could|will|would) you (?:pay|buy|check out)\b.*\?\s*$")
    test="        if _mt(r\"\\s*(?:"+'|'.join(checks)+")\",text,_i):return text\n"
    return replace(s,old,old.replace('        for clause in',test+'        for clause in'))
def variants(raw):
    v=T['variants'](raw)
    s=v['base107']
    q=rename(s)
    scoped=rename(terminal(forms(s)))
    choice=rename(terminal(forms(v['preference'])))
    return dict(phrase=q,deny=authority(q,True,False),ask=authority(q,False,True),scope=scoped,
                speech=authority(q,True,True),safe=authority(scoped,True,True),guard=authority(choice,True,True))
def generate(root):
    meta=read(root/'meta.json')
    raw=(T['F']/'agent_v107.py').read_bytes()
    def outside(s):
        tree=ast.parse(s)
        for f in ast.walk(tree):
            if isinstance(f,ast.FunctionDef)and f.name in ('note_reply','cap_stop','reply_holds'):f.body=[]
        return ast.dump(tree)
    ref=outside(raw)
    for arm,s in variants(raw).items():
        data=s.encode()
        assert len(data)<900000 and outside(s)==ref
        compile(s,'agent.py','exec')
        p=root/f'arms/{arm}.py'
        if p.exists():assert p.read_bytes()==data
        else:p.write_bytes(data)
        meta[arm]=dict(bytes=len(data),sha256=sha(data),room=899999-len(data))
        print(arm,meta[arm],flush=True)
    (root/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':generate(Path(sys.argv[1]))
