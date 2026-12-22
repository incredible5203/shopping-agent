"""Reconstruct the two approved changes from frozen v106, without a trial source."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v106-build/implement-Codex.py'))
read,git,sha,BASE=[I[n]for n in ('read','git','sha','PIN')]
PIN='7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625'
PLAN='d0e2caa491900f2a9deb244b3630ab12eb2f4c34'
META=dict(sha256=PIN,bytes=899912,room=87)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v107-plan'
    for f in (F/'agent_v106.py',F/'agent_v106.json',F/'update-plan-agent-v107-Codex-2026-12-22.md',p/'decision-Codex.json'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v106.py').read_bytes()
    assert sha(base)==BASE and len(base)==899907
    decision=read(p/'decision-Codex.json')
    assert decision['selected']==META and decision['control']==I['META']
    for name,h in decision['records'].items():assert sha((p/name).read_bytes())==h
    rows=base.decode().splitlines(True)
    match="full(r'(please|you may) pay( now)?|i approve|go ahead',instruction)"
    qual='eligible and asking and active and not self.process'
    for line in (8216,8217,8244,8245,8251):
        assert rows[line-1].count(qual)==1
        rows[line-1]=rows[line-1].replace(qual,'priced_reply')
    rows[8213]+='            priced_reply='+qual+'\n            pay=eligible and '+match+'\n'
    rows[8226]=rows[8226].replace('or edit and asking','or(edit or pay)and asking')
    rows[8235]=rows[8235].replace(match,'pay')
    s=rows[8243]
    hold="_ga(self,'fixed_at',0)"
    s=s.replace("and _ga(self,'cart_rule',None)==(turn-1,True)and full(",f"and(_ga(self,'cart_rule',None)==(turn-1,True)or {hold})and({hold}and full(eta_reply,instruction)or full(")
    rows[8243]=s.replace("',instruction):self.cart_pause","',instruction)):self.cart_pause")
    data=''.join(rows).encode()
    assert len(data)==899912 and sha(data)==PIN,(len(data),sha(data))
    old,new=[ast.parse(s)for s in (base,data)]
    before,after=[next(f for f in ast.walk(t)if isinstance(f,ast.FunctionDef)and f.name=='note_reply')for t in (old,new)]
    for name,sites in decision['sites'].items():
        assert sorted([i.lineno,type(i.ctx).__name__]for i in ast.walk(after)if isinstance(i,ast.Name)and i.id==name)==sites
    after.body=before.body
    assert ast.dump(new)==ast.dump(old)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/chain107.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v107.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
