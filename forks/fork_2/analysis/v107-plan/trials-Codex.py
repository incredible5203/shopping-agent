"""Generate disposable permission interventions with a size and AST boundary check."""
from pathlib import Path
import ast,sys,runpy,json
J=Path(__file__).resolve().parent
I=runpy.run_path(str(J.parent/'v106-build/implement-Codex.py'))
read,sha=I['read'],I['sha']
def variants(base):
    assert sha(base)==I['PIN']
    s=base.decode()
    def sub(v,key,line):
        assert v.count(key)==1,key
        return v.replace(key,line)
    def pay(t):
        clause="full(r'(please|you may) pay( now)?|i approve|go ahead',instruction)"
        k="or self.same_instruction(instruction)or "+clause+":"
        t=sub(t,k,'or self.same_instruction(instruction)or pay:')
        k='            eligible=direct and topic and not events'
        t=sub(t,k,k+'\n            pay=eligible and '+clause)
        return sub(t,'or edit and asking and not self.process and _ga(self,\'fixed_at\',None)',"or(edit or pay)and asking and not self.process and _ga(self,'fixed_at',None)")
    def stop(t,wide=False):
        k="or _ga(self,'cart_cancelled',False))and name==self.role('cart')"
        t=sub(t,k,"or "+(''if wide else 'self.msg_used==self.msg_limit and ')+"_ga(self,'fixed_at',0)"+k)
        return sub(t,"_ga(self,'cart_pause',False)","_ga(self,'cart_pause',0)").replace("_ga(self,'cart_cancelled',False))and name==self.role('cart')","_ga(self,'cart_cancelled',0))and name==self.role('cart')")
    def fee(t):
        return sub(t,'if (self.cart_view is not None or self.cart_lines)and not(self.current_view()and self.free_shipping(self.cart_view)):','if not(self.current_view()and self.free_shipping(self.cart_view)):')
    return dict(base106=s,reply=pay(s),last=stop(s),joint=stop(pay(s)),always=stop(s,True),fee=fee(s),combined=fee(stop(pay(s))))
def build(root,path):
    raw=path.read_bytes()
    (root/'arms').mkdir(parents=True,exist_ok=True)
    meta={}
    def other(t):
        a=ast.parse(t)
        for f in ast.walk(a):
            if isinstance(f,ast.FunctionDef)and f.name in ('act','note_reply'):f.body=[]
        return ast.dump(a)
    ref=other(raw)
    for k,s in variants(raw).items():
        data=s.encode()
        compile(data,'agent.py','exec')
        assert other(s)==ref and len(data)<900000
        meta[k]=dict(bytes=len(data),room=899999-len(data),sha256=sha(data))
        print(k,meta[k],flush=True)
        dst=root/f'arms/{k}.py'
        if dst.exists():assert dst.read_bytes()==data
        else:dst.write_bytes(data)
    (root/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else I['F']/'agent_v106.py')
