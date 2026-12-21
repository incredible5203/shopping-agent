"""Re-run the approved ancillary studies with the scratch intervention in place of reply."""
from pathlib import Path
import runpy,sys,json,subprocess
J=Path(__file__).resolve().parent
P=J.parent/'v100-plan'
T=runpy.run_path(str(P/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def run(q):
    root=q/'retention'
    root.mkdir(exist_ok=True)
    t=root/'arms/reply.py'
    if not t.exists():T['build'](root,P.parent.parent/'agent_v99.py')
    m=read(q/'meta.json')['combined']
    data=(q/'arms/combined.py').read_bytes()
    assert sha(data)==m['sha256']
    t.write_bytes(data)
    (root/'meta.json').write_text(json.dumps(dict(read(root/'meta.json'),reply=m)))
    results={}
    for name in ('wording','headroom','follow','shipping','retained'):
        script=P/(name+'-Codex.py')
        code=script.read_text().replace('(J/','(root/').replace("runpy.run_path(str(root/'contrast-Codex.py'))","runpy.run_path(str(J/'contrast-Codex.py'))")
        target=name+('-reply'if name=='retained'else '')+'-Codex.json'
        script2=root/script.name
        script2.write_text('root='+repr(str(root))+'\n'+code.replace('J=Path(__file__).resolve().parent','J=Path('+repr(str(P))+')\nroot=Path(root)'))
        subprocess.run([sys.executable,'-IB',str(script2),str(root),'reply'],check=True)
        b,r=read(P/target),read(root/target)
        if 'program'in b:b['program']=m
        if 'intervals'in b:b['intervals']['program']=m['sha256']
        assert r==b,name
        if 'archive'in r:assert (P/(target+'.xz')).read_bytes()==(root/(target+'.xz')).read_bytes()
        results[name]=sha((root/target).read_bytes())
        print('Checked',name,flush=True)
    (J/'preserved-Codex.json').write_text(json.dumps(dict(program=m,reports=results),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
