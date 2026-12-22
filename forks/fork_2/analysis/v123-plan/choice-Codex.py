"""Join only the formal refusal check to the independently checked reply and amount proposal."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
O=runpy.run_path(str(K/'order-Codex.py'))
R=O['R']
def factor(text):
    old="self.role(OFF)or self.role('open')"
    call='self.offer_tool()'
    assert text.count(old)==7
    lines=text.splitlines(True)
    back=lines.copy()
    changes=[]
    for i,line in enumerate(lines):
        if old in line and line.strip()!='return '+old:
            changes.append(i)
            lines[i]=line.replace(old,call)
            back[i]=lines[i].replace(call,old)
    assert len(changes)==6 and ''.join(back)==text
    return ''.join(lines)
def build(q,out):
    old=json.loads((q/'meta.json').read_text())
    m={}
    (out/'arms').mkdir(parents=True,exist_ok=True)
    for name in ('base','share','combined'):
        b=(q/'arms'/(name+'.py')).read_bytes()
        assert R['sha'](b)==old[name]['sha256']
        if name=='base':assert b==(K.parents[1]/'agent_v122.py').read_bytes()
        else:
            text=factor(b.decode())
            if name=='combined':text=O['veto'](text)
            b=text.encode()
        assert len(b)<900000
        compile(b,name,'exec')
        (out/'arms'/(name+'.py')).write_bytes(b)
        m[name]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
        print(name,m[name],flush=True)
    (out/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
    return m
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
