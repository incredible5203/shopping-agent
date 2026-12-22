"""Test retaining a live price through another neutral response. Never restore a withdrawn amount."""
from pathlib import Path
import runpy,sys,json,ast
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def carry(s):
    k="            eligible=direct and topic and not events"
    assert s.count(k)==1
    test='eligible and asking and active and not self.process'
    assert s.count(test)==5 and 'priced_reply'not in s
    s=s.replace(test,'priced_reply').replace(k,k+'\n            priced_reply='+test)
    lines=s.splitlines(True)
    pos,=[i for i,t in enumerate(lines)if "if priced_reply and _ga(self,'cart_rule',None)==(turn-1,True)and full(r'(?:can|could" in t]
    lines[pos]=lines[pos].replace("and _ga(self,'cart_rule',None)==(turn-1,True)and full(","and(_ga(self,'cart_rule',None)==(turn-1,True)or _ga(self,'fixed_at',0))and(_ga(self,'fixed_at',0)and full(eta_reply,instruction)or full(").replace("',instruction):self.cart_pause","',instruction)):self.cart_pause")
    return ''.join(lines)
def make(q):
    meta=read(q/'meta.json')
    for parent,arm in [('base106','neutral'),('reply','chain')]:
        raw=(q/f'arms/{parent}.py').read_bytes()
        assert sha(raw)==meta[parent]['sha256']
        s=carry(raw.decode())
        data=s.encode()
        compile(s,'trial.py','exec')
        assert len(data)<900000
        def other(src):
            t=ast.parse(src)
            for f in ast.walk(t):
                if isinstance(f,ast.FunctionDef)and f.name=='note_reply':f.body=[]
            return ast.dump(t)
        assert other(s)==other(raw)
        meta[arm]=dict(bytes=len(data),room=899999-len(data),sha256=sha(data))
        dst=q/f'arms/{arm}.py'
        if dst.exists():assert dst.read_bytes()==data
        else:dst.write_bytes(data)
        print(arm,meta[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':make(Path(sys.argv[1]))
