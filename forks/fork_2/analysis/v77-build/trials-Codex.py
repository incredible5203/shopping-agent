"""Generate bounded alternatives from the audited source and preserve all pre-v77 checks."""
from pathlib import Path
import runpy,sys,json
P=Path(__file__).parent.parent/'v77-plan'
V=runpy.run_path(str(P/'trials-Codex.py'))
one=V['one']
def build(name):
    if name in ('v76','answered'):return V['build'](name)
    assert name in ('marker','plain')
    source=V['build']('answered')
    scope=(r"not re.search(r'\b(following|next)\b',self.request.partition('.')[0],re.I)" if name=='marker'
           else r"re.match(r'(please )?(buy|order) '+' and '.join(r'(one|1|an?) '+re.escape(i.name)for i in self.items)+r'\.',self.request,re.I)")
    old='if self.msg_used==1 else self.request'
    new='if (plain:=self.msg_used==1 and '+scope+')else self.request'
    source=one(source,old,new)
    return one(source,'not(limited and self.msg_used==','not(limited and plain and self.msg_used==')
def make(q,arms):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    file=q/'sources.json'
    data=json.loads(file.read_bytes())if file.exists()else dict(control=V['pin'],trials={})
    for arm in arms:
        s=build(arm)
        raw=s.encode()
        print(arm,len(raw),V['H'](s),flush=True)
        assert len(raw)<900000
        compile(raw,'agent.py','exec')
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=V['H'](s))
    file.write_text(json.dumps(data,sort_keys=True))
if __name__=='__main__':make(Path(sys.argv[1]),sys.argv[2:])
