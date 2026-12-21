"""Generate disposable interpretations and fail if any transformation drifts."""
from pathlib import Path
import sys,runpy,ast,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v105-build/implement-Codex.py'))
read,sha,pin=[I[k]for k in ('read','sha','PIN')]
def variants(raw):
    assert sha(raw)==pin and len(raw)==899790
    names={'_near_holds':'_x','_amounts':'_y'}
    back={v:k for k,v in names.items()}
    smaller=I['replace_names'](raw,names)
    assert I['replace_names'](smaller,back)==raw
    tree=ast.parse(smaller)
    for n in ast.walk(tree):
        if isinstance(n,ast.Name):n.id=back.get(n.id,n.id)
        elif isinstance(n,ast.FunctionDef):n.name=back.get(n.name,n.name)
    assert ast.dump(tree)==ast.dump(ast.parse(raw))
    s=smaller.decode()
    def sub(v,key,line):
        assert v.count(key)==1,key
        return v.replace(key,line)
    def before(v,key,line):return sub(v,key,line+'\n'+key)
    price='                    if turn==self.msg_limit:self.cart_pause=True'
    def seal(t,strict=False,ledger=False):
        cap="self.cart_at,self.held_cart()"if ledger else "self.cart_at"
        t=before(t,price,'                    self.fixed_at='+cap)
        guard=""if strict else "self.cart_rule[1]and "
        probe="(v:=_ga(self,'fixed_at',None))is not None and "
        check="v!=("+cap+")"
        return before(t,'        if self.finished or self.left()<=0:\n            return\'the store episode has no remaining action\'', '        if '+probe+guard+check+':return self.condition_hold()')
    def label(t):
        k='(?:that|the) (?:price|total|amount) (?:seems|looks|sounds) (?:fine|good|reasonable|okay|ok)'
        return sub(t,k,k+r'|(?:my|the) (?:label|card|tag|sign) should (?:say|read) ["“][^"“”]+["”]')
    def pause(t):return sub(t,price,'                    self.cart_pause=True')
    stable=label(seal(s,ledger=True))
    stable=sub(stable,'self.fixed_at=self.cart_at,self.held_cart()', "self.fixed_at=_ga(self,'fixed_at',None)or(self.cart_at,self.held_cart())")
    stable=before(stable,"                    if self.cart_rule[1]:self.cart_pause=True","                    if edit:self.fixed_at=None")
    inscribed=sub(stable,r'(?:my|the) (?:label|card|tag|sign) should (?:say|read) ["“][^"“”]+["”]',
        r'(?:my|the) (?:label|card|tag|sign) (?:says|reads|should (?:say|read)) ["“][^"“”]+["”]|(?:please )?put ["“][^"“”]+["”] on (?:the|my) (?:sign|label|tag|card)')
    return dict(inscribed=inscribed,stable=stable,base105=raw.decode(),rename=s,seal=seal(s),strict=seal(s,True),ledger=seal(s,ledger=True),
        label=label(s),both=label(seal(s,ledger=True)),pause=pause(s),joined=pause(label(seal(s,ledger=True))))
def build(root,source):
    meta={}
    (root/'arms').mkdir(parents=True,exist_ok=True)
    for k,s in variants(source.read_bytes()).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        meta[k]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        f=root/f'arms/{k}.py'
        if f.exists():assert f.read_bytes()==raw
        else:f.write_bytes(raw)
        print(k,len(raw),flush=True)
    (root/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v105.py')
