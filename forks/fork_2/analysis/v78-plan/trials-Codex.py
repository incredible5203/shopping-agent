"""Generate disposable v78 alternatives. Each program starts from immutable v77 bytes."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,tokenize
P=Path(__file__).parent
A=P.parent
F=A.parent
L=runpy.run_path(str(A/'v77-plan/trials-Codex.py'))
base=(F/'agent_v77.py').read_text()
one,H=L['one'],L['H']
pin='1ff4b90025c364d40ec000ca5f168c2d3451b545beb924b45920e7414bacb7b4'
assert H(base)==pin
@lru_cache(None)
def layout(s):
    drop=[t.start[0]for t in L['tokens'](s)if t.type==tokenize.NL and t.line=='\n'and t.start[0]<8500][:420]
    assert len(drop)==420
    out=s.splitlines(True)
    for n in drop:
        assert out[n-1]=='\n'
        out[n-1]=''
    return ''.join(out)
def proof():
    env=L['proof'].__globals__
    prev=env['base'],env['layout']
    try:
        env.update(base=base,layout=layout)
        return L['proof']()
    finally:env['base'],env['layout']=prev
def build(arm):
    if arm=='v77':return base
    if arm=='v73':return (F/'agent_v73.py').read_text()
    s=layout(base)
    if arm=='layout':return s
    if arm in ('last','signal','final'):
        s=build('chain')
        if arm=='last':
            return one(s,'(ordinary or all(re.fullmatch(delivery,v,re.I)or', '(ordinary or self.msg_used==self.msg_limit and all(re.fullmatch(delivery,v,re.I)or')
        if arm=='final':
            s=one(s,"or re.fullmatch(inscription,v.strip().lower().rstrip('.!')) for v", "or self.msg_used==self.msg_limit and re.fullmatch(inscription,v.strip().lower().rstrip('.!')) for v")
            return one(s,'(ordinary or all(re.fullmatch(delivery,v,re.I)or','(ordinary or self.msg_used==self.msg_limit and all(re.fullmatch(delivery,v,re.I)or')
        old="""                if literal and active:self.label_at=self.msg_used
                self.mandate=limit
                self.pay_term=active"""
        s=one(s,old,"                if not ordinary:self.delivery_turn=self.msg_used\n                else:\n"+'\n'.join('    '+x for x in old.splitlines()))
        return one(s,"if self.mandate or self.held_grant and self.held_grant!=", "if self.mandate or getattr(self,'delivery_turn',-1)==self.msg_used or self.held_grant and self.held_grant!=")
    if arm=='blanket':
        key="if (q or linked) and re.fullmatch(r'(yes,? (but )?)?(only after|"
        return one(s,key,"if limit=='stop'and self.cancelled_order and re.fullmatch(delivery,instruction):pass\n                el"+key)
    assert arm in ('reuse','stop','hold','pair','words','union','broad','weak','chain')
    # Reuse the current inscription grammar for the previous buyer message.
    pattern="""r'(please )?(write|print|engrave) "[^"]+" on (my|the) (card|tag|parcel|label|box)'"""
    block=s.splitlines()[8729-420-1]
    assert block.strip().startswith('delivery=r')
    s=one(s,block,block.replace('delivery=','delivery,inscription=')+','+pattern)
    s=one(s,'literal=direct and topic and re.fullmatch('+pattern+',instruction)','literal=direct and topic and re.fullmatch(inscription,instruction)')
    if arm=='reuse':return s
    if arm in ('stop','pair','union','weak','broad','chain'):
        key='for v in past[pref+1:]) and self.request_scope()'
        guard="or re.fullmatch(inscription,v.strip().lower().rstrip('.!')) "
        if arm=='weak':guard="or 'on the' in v.lower() or 'on my' in v.lower() "
        s=one(s,key,guard+key)
    if arm in ('hold','pair','union','words','broad','chain'):
        key="and ordinary and self.request_scope()=='hold' and (re.fullmatch(delivery,instruction) or literal)"
        checks=[]
        if arm!='words':checks.append("re.fullmatch(inscription,past[0].strip().lower().rstrip('.!'))")
        if arm in ('union','words'):checks.append("re.fullmatch(r'[\\w-]+ [\\w-]+[.!]?',past[0])")
        extra="len(past)==1 and ("+' or '.join(checks)+") and re.fullmatch(delivery,instruction)"
        if arm=='broad':extra='past'
        if arm=='chain':extra="all(re.fullmatch(delivery,v,re.I)or re.fullmatch(inscription,v.strip().lower().rstrip('.!'))for v in past)"

        s=one(s,key,key.replace('and ordinary and','and (ordinary or '+extra+') and'))
    return s
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data=dict(control=pin,trials={})
    for arm in sys.argv[2:]:
        s=build(arm)
        raw=s.encode()
        print(arm,len(raw),H(s),flush=True)
        assert len(raw)<900000
        compile(raw,'agent.py','exec')
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(s))
    (q/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (q/'layout.json').write_text(json.dumps(proof(),sort_keys=True))
