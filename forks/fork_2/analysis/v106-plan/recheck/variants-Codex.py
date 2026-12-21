"""Derive isolated follow-up probes. No development or frozen file is changed."""
from pathlib import Path
import ast,json,runpy,sys
J=Path(__file__).resolve().parent
P=J.parent
T=runpy.run_path(str(P/'trials-Codex.py'))
read,sha=T['read'],T['sha']
replace_names=T['I']['replace_names']
def variants(source):
    raw=source.read_bytes()
    assert sha(raw)==read(P/'verified-Codex.json')['program']['sha256']
    short=replace_names(raw,{'_near_words':'_z'})
    assert replace_names(short,{'_z':'_near_words'})==raw
    def tree(blob):
        tree=ast.parse(blob)
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef)and node.name=='_z':node.name='_near_words'
            if isinstance(node,ast.Name)and node.id=='_z':node.id='_near_words'
        return ast.dump(tree)
    assert tree(short)==tree(raw)
    s=short.decode()
    def sub(v,key,line):
        assert v.count(key)==1,key
        return v.replace(key,line)
    k="            eligible=direct and topic and not events"
    edit="                edit=full(r'(please|you may) (edit|change) (my|the) (cart|basket) (only|and pay now)',instruction)"
    base=sub(sub(s,edit+'\n',''),k,k+'\n'+edit[4:].replace('edit=full','edit=eligible and full'))
    rule="elif eligible and active and(p:=_ga(self,'cart_rule',None))and p[0]==turn-1:"
    scoped=sub(base,rule,rule.split('and p[0]')[0]+"and(p[0]==turn-1 or edit and asking and not self.process and _ga(self,'fixed_at',None)):")
    # Negative control. Simply discarding the snapshot may drop a price term or the edit-only wait.
    clear=sub(base,k+'\n'+edit[4:].replace('edit=full','edit=eligible and full'),
        k+'\n'+edit[4:].replace('edit=full','edit=eligible and full')+"\n            if edit and asking and not self.process:self.fixed_at=None")
    return dict(compact=short,scoped=scoped.encode(),clear=clear.encode())
def build(q):
    meta=read(q/'meta.json')
    for arm,raw in variants(q/'arms/inscribed.py').items():
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        f=q/f'arms/{arm}.py'
        if f.exists():assert f.read_bytes()==raw
        else:f.write_bytes(raw)
        meta[arm]=dict(sha256=sha(raw),bytes=len(raw),room=899999-len(raw))
        print(arm,meta[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]))
