"""Generate disposable interpretations and fail if any transformation drifts."""
from pathlib import Path
import sys,runpy,ast,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v104-build/implement-Codex.py'))
read,sha,pin=[I[k]for k in ('read','sha','PIN')]
def variants(raw):
    assert sha(raw)==pin and len(raw)==899759
    names={'_plain_words':'_o','_roots':'_q','_text_words':'_t'}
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
    key="            if eligible and asking and active and not self.process and instruction=='i waive my checkout limit'"
    price='if turn==self.msg_limit:self.cart_pause=True'
    def hold(t,rx):
        return before(t,key,"            if eligible and asking and active and not self.process and _ga(self,'cart_rule',None)==(turn-1,True)and "+rx+":self.cart_pause=True;self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active")
    def expr(rx):return "full(r'"+rx+"',instruction)"
    query=r'(?:can|could|may|would) you (?:change|edit|update) (?:my|the) (?:cart|basket) without (?:paying|charging me|checking out)\??'
    reported=r'(?:the )?(?:shop|store|seller|merchant) (?:said|told me) .+'
    opinion=r'(?:that|the) (?:price|total|amount) (?:seems|looks|sounds) (?:fine|good|reasonable|okay|ok)'
    clause=expr('|'.join((query,reported,opinion)))
    quoted=reported.removesuffix('.+')+r'["“][^"“”]+["”]'
    scoped=hold(s,expr('|'.join((query,quoted,opinion))))
    guarded=hold(s,clause)
    wide=hold(s,"not full(yes_cap,instruction)")
    pause=sub(s,price,'self.cart_pause=True')
    return dict(scoped=scoped,quoted=hold(s,expr(quoted)),base104=raw.decode(),rename=s,question=hold(s,expr(query)),reported=hold(s,expr(reported)),opinion=hold(s,expr(opinion)),
                guarded=guarded,wide=wide,pause=pause,joint=hold(pause,clause))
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
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v104.py')
