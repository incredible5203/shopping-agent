"""Generate disposable v101 interventions from exact v100 bytes. No production writes."""
from pathlib import Path
import ast,sys,runpy,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v100-build/implement-Codex.py'))
read,sha,pin=[I[k]for k in ('read','sha','PIN')]
def variants(raw):
    assert sha(raw)==pin and len(raw)==899658
    replace=I['replace_names']
    small=replace(raw,{'_Strs':'_L'})
    assert replace(small,{'_L':'_Strs'})==raw
    tree=ast.parse(small)
    for n in ast.walk(tree):
        if isinstance(n,ast.Name)and n.id=='_L':n.id='_Strs'
    assert ast.dump(tree)==ast.dump(ast.parse(raw))
    s=small.decode()
    def before(s,key,line):
        assert s.count(key)==1
        return s.replace(key,line+'\n'+key)
    def revise(s,change):
        return before(s,'            fixed=eligible and full(',r"""            if eligible and asking and active and not self.process and full(r'please use the [\w -]+ instead\. wait for my (approval|permission)',instruction):"""+change)
    def pause(s):
        return before(s,'                if p[1]and(m:=full(yes_cap,instruction)):',r"""                if p[1]and past and full(yes_cap,past[-1].lower().rstrip('.!'))and(literal or full(eta_reply,instruction)or full(r'(should|may|can) i (waive|remove|lift) my (price|checkout) (limit|ceiling)\??',instruction)):self.cart_pause=True;self.delivery_turn,self.delivery_term=turn,active""")
    def protect(s):
        narrow=pause(s)
        a=':self.cart_pause=True;self.delivery_turn,self.delivery_term=turn,active'
        assert narrow.count(a)==1
        return narrow.replace(a,':self.cart_pause=True;self.pay_term=active')
    def failed(s):
        return before(s,"        if self.reply_failed and(p:=_ga(self,'cart_rule',None))",r"""        if self.reply_failed and(p:=_ga(self,'cart_rule',None))and p==(turn-1,True)and not(self.process or events):self.cart_pause=True""")
    def sticky(s):
        return s.replace('if turn==self.msg_limit:self.cart_pause=True','self.cart_pause=True')
    BOTH='self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active'
    return dict(base100=raw.decode(),rename=s,amount=revise(s,'self.pay_term=active'),wait=revise(s,'self.delivery_turn,self.delivery_term=turn,active'),
        revision=revise(s,BOTH),neutral=pause(s),failed=failed(s),hold=failed(pause(s)),sticky=sticky(s),
        protect=protect(s),protected=failed(protect(s)),combined=revise(failed(protect(s)),BOTH),
        joint=revise(failed(pause(s)),BOTH),early=sticky(revise(failed(pause(s)),BOTH)))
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
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v100.py')
