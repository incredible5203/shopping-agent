"""Generate disposable candidates from frozen v78. No intervention changes a tool or prompt."""
from pathlib import Path
from functools import lru_cache
from itertools import combinations
import sys,runpy,tokenize,json
J=Path(__file__).parent
A=J.parent
F=A.parent
L=runpy.run_path(str(A/'v77-plan/trials-Codex.py'))
one,H=L['one'],L['H']
base=(F/'agent_v78.py').read_text()
pin='832aca56b61966dcc0ce22627e4f11b8967a3af12436a02d30183b098971be81'
assert H(base)==pin
variants=[''.join(x)for n in range(1,5)for x in combinations('nrac',n)]
variants[variants.index('c')]='cap'
arms=['v78','layout']+variants+['sticky','anyterm']
@lru_cache(None)
def layout(s):
    drop=[t.start[0]for t in L['tokens'](s)if t.type==tokenize.NL and t.line=='\n'and t.start[0]<8200][:365]
    assert len(drop)==365
    out=s.splitlines(True)
    for n in drop:
        assert out[n-1]=='\n'
        out[n-1]=''
    return ''.join(out)
def proof():
    e=L['proof'].__globals__
    prev=e['base'],e['layout']
    try:
        e.update(base=base,layout=layout)
        return L['proof']()
    finally:e['base'],e['layout']=prev
def build(arm):
    if arm=='v78':return base
    if arm=='v73':return (F/'agent_v73.py').read_text()
    s=layout(base)
    if arm=='layout':return s
    assert arm in arms
    flags='nrac'if arm in ('sticky','anyterm')else ('c'if arm=='cap'else arm)
    if 'n'in flags:
        token="inscription,v.strip().lower().rstrip('.!')"
        assert s.count(token)==2
        s=s.replace(token,"inscription,' '.join(v.lower().split()).rstrip('.!')")
    if 'a'in flags:
        s=one(s,'banned=[x for x in entries if re.fullmatch(r"wait for my approval|',
            'banned=[x for x in entries if re.fullmatch(r"wait for my (approval|permission)|')
    if 'c'in flags:
        s=one(s,'if not ordinary:self.delivery_turn=self.msg_used','if not ordinary:self.delivery_turn,self.delivery_term=self.msg_used,active')
    if 'r'in flags or 'c'in flags:
        key="        elif getattr(self,'joint_at',-1)==self.msg_used-1:self.joint_at+=1"
        text="\n        if getattr(self,'delivery_turn',-1)==self.msg_used-1:"
        if arm=='sticky':text+="self.delivery_turn=self.msg_used"
        else:
            if 'r'in flags:
                text+="\n            if self.reply_failed or direct and topic and (literal or re.fullmatch(delivery,instruction)):self.delivery_turn=self.msg_used"
            if 'c'in flags:
                head="elif" if 'r'in flags else 'if not self.reply_failed and'
                recover="direct and topic and not self.pay_term"
                if arm!='anyterm':recover+=" and instruction in ('go ahead','i approve','please pay now','you may pay now')"
                text+='\n            '+head+' '+recover+':self.pay_term=self.delivery_term'
        s=one(s,key,key+text)
    return s
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data=dict(control=pin,trials={})
    for arm in ['v73']+arms:
        s=build(arm)
        raw=s.encode()
        print(arm,len(raw),H(s),flush=True)
        assert len(raw)<900000
        compile(raw,'agent.py','exec')
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(s))
    (q/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (q/'layout.json').write_text(json.dumps(proof(),sort_keys=True))
