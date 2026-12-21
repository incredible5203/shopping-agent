"""Generate disposable approval and amount experiments on one measured input."""
import runpy,sys,json
from pathlib import Path
from hashlib import sha256
J=Path(__file__).parent
F=J.parent.parent
P=J.parent/'v90-plan'
D=runpy.run_path(str(P/'change-dual-Codex.py'))
pin='84061cf2646bffbd1e3794ffc69301a354b45fd569bd42a02dcd6bac188f1315'
base=(F/'agent_v90.py').read_text()
assert __debug__ and sha256(base.encode()).hexdigest()==pin and len(base.encode())==899986
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def expand(s):
    return once(s,'_RR=list[_Record]\n','').replace('_RR','list[_Record]')
def compact(s):return D['patch'](expand(s))
def repeat(s):
    a="or full(delivery,instruction)or full(r'(?:thanks|thank you)"
    return once(s,a,r"or full(delivery,instruction)or full(r'when (will|would) (it|the order|my order) arrive\??|please wait',instruction)or full(r'(?:thanks|thank you)")
def waiver(s):
    return once(s,"if adj and not self.reply_failed and known and topic and instruction=='i waive my checkout limit'", "if not self.reply_failed and known and topic and instruction=='i waive my checkout limit'")
def amount(s,form):
    a,=[v for v in s.splitlines()if 'turn==1 and direct and topic and not(limit or active' in v]
    t=once(a,"and full(r'(?:please )?(?:buy|order) '","and (u:=full(r'(?:please )?(?:buy|order) '")
    t=once(t,'(?:exceeds|is at least) [0-9]{1,9} [a-z]+(?: [a-z]+)?','(exceeds|is at least) ([0-9]{1,9}) ([a-z]+(?: [a-z]+)?)')
    val="(int(u[2]),u[1]!='exceeds')"
    if form=='inclusive':val='(int(u[2]),False)'
    if form!='assume':val+="if u[3]=='us cents'else None"
    t=once(t,',brief):self.delivery_turn,self.delivery_term=turn,None',',brief)):self.delivery_turn,self.delivery_term=turn,'+val)
    return once(s,a,t)
def attribution(s):
    a="turn==1 and direct and topic and not(limit or active"
    return once(s,a,"turn==1 and (direct or any(answer=={'data':{'reply':words,k:'buyer'}}or answer=={'reply':{'reply':words,k:'buyer'}}for k in actors))and topic and not(limit or active")
def units(s):
    mark="if u[3]=='us cents'else None"
    s=once(s,"brief)):self.delivery_turn,self.delivery_term=turn,(int(u[2])","brief)):\n                self.delivery_turn,self.delivery_term=turn,(int(u[2])")
    s=once(s,mark,mark+"\n                if not self.delivery_term:self.unpriced=turn")
    anchor="            if self.reply_failed or topic and(not known or full(inscription,instruction)"
    return once(s,anchor,"            if getattr(self,'unpriced',-1)==turn-1 and(self.reply_failed or not known or not topic or instruction not in('i waive my checkout limit','i waive my checkout limit. please pay now')):self.delivery_turn=self.unpriced=turn\n"+anchor)
def build(n):
    assert n in names
    if n=='base90':return base
    s=compact(base)
    if n in ('units','unknown91'):return units(build('bound' if n=='units' else 'joined91'))
    if n in ('bound','assume','inclusive','price91','joined91','sender91'):s=amount(s,n)
    if n in ('again','again91','price91','joined91','sender91'):s=repeat(s)
    if n in ('waiver','again91','joined91','sender91'):s=waiver(s)
    if n in ('nested','sender91'):s=attribution(s)
    return s
names='base90 slim bound assume inclusive again waiver again91 price91 joined91 nested sender91 units unknown91'.split()
def meta(s):
    b=s.encode()
    return dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'sources.json'
    data=json.loads(path.read_bytes())
    for arm in sys.argv[2:]or names:
        s=build(arm)
        compile(s,arm,'exec')
        (q/f'arms/{arm}.py').write_text(s)
        data['trials'][arm]=meta(s)
        print(arm,meta(s),flush=True)
    path.write_text(json.dumps(data,sort_keys=True))
