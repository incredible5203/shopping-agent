"""Generate disposable factorial treatments. No shop or product identifiers enter the sources."""
from pathlib import Path
from hashlib import sha256
import ast,json,sys
J=Path(__file__).resolve().parent
F=J.parent.parent
PIN='7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625'
def sha(b):return sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def replace(src,a,b):
    assert src.count(a)==1,a
    return src.replace(a,b)
def variants(raw):
    assert sha(raw)==PIN
    base=raw.decode()
    def pause(s):
        return replace(s,"if turn==self.msg_limit:self.cart_pause=True\n                    self.pay_term=min(active,","self.cart_pause=True\n                    self.pay_term=min(active,")
    def preference(s):
        old="instead[.,] wait for my (approval|permission)',instruction):self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active"
        return replace(s,old,old+";self.cart_pause=bool(_ga(self,'fixed_at',0))or _ga(self,'cart_pause',0)")
    def cap(s):
        old='(?: now| right away)?",instruction)\n                action='
        return replace(s,old,'(?: now| right away)?(?: if the total is .+)?",instruction)\n                action=')
    def compress(s):
        assert s.count('priced_reply')==6 and 'priced_ok'not in s
        return s.replace('priced_reply','priced_ok')
    def waiver(s):
        k="instruction=='i waive my checkout limit'and _ga(self,'cart_rule',None)==(turn-1,True)"
        return replace(s,k,k.replace('and _ga','and(_ga')+"or _ga(self,'fixed_at',0))")
    def tighter(s):
        old='(?: now| right away)?",instruction)\n                action='
        return replace(s,old,'(?: now| right away)?(?: if (?:the )?(?:total|price|amount due) is .+)?",instruction)\n                action=')
    def shorten(s):
        assert s.count('priced_reply')==6 and 'capped' not in s[s.index('    def note_reply('):s.index('    def take_heard(')]
        return s.replace('priced_reply','capped')
    return dict(minimal=shorten(base),bundle=preference(tighter(shorten(base))),base107=base,short=compress(base),pause=pause(base),preference=preference(base),
                cap=cap(base),joint=preference(cap(compress(base))),allthree=pause(preference(cap(compress(base)))),
                waiver=waiver(base),wide=tighter(base))
def generate(root,path):
    raw=path.read_bytes()
    sources=variants(raw)
    (root/'arms').mkdir(parents=True,exist_ok=True)
    def outside(s):
        tree=ast.parse(s)
        f,=[i for i in ast.walk(tree)if isinstance(i,ast.FunctionDef)and i.name=='note_reply']
        f.body=[]
        return ast.dump(tree)
    boundary=outside(raw)
    meta={}
    for arm,s in sources.items():
        data=s.encode()
        compile(data,'agent.py','exec')
        assert outside(s)==boundary
        assert len(data)<900000,(arm,len(data))
        meta[arm]=dict(bytes=len(data),sha256=sha(data),room=899999-len(data))
        dst=root/f'arms/{arm}.py'
        if dst.exists():assert dst.read_bytes()==data
        else:dst.write_bytes(data)
        print(arm,len(data),flush=True)
    (root/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v107.py')
