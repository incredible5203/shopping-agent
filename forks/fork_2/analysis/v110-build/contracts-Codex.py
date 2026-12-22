"""Re-run the approved product, price, buyer and workload trials in a temporary location."""
from pathlib import Path
import runpy,sys,json,subprocess
J=Path(__file__).resolve().parent
P=J.parent/'v110-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def run(job,q):
    u=q/'replay'
    assert (u/'arms/bundle.py').read_bytes()==(q/'arms/bundle110.py').read_bytes()
    assert read(u/'meta.json')['bundle']==I['META']
    target=q/'contracts'
    target.mkdir(exist_ok=True)
    file=P/(job+'-Codex.py')
    code=file.read_text()
    head,main=code.rsplit("if __name__=='__main__':",1)
    if job=='contracts':
        head=head.replace("(J/'dialogue-","(target/'dialogue-")
    if job=='effort':main=main.replace("dst=J/","dst=target/")
    if job=='duty':main=main.replace("dst=J/","dst=target/").replace("(J/'duty-","(target/'duty-")
    if job=='cross':main=main.replace('dst=J/','dst=target/')
    if job=='contracts':main=main.replace("(J/'contracts-","(target/'contracts-")
    sys.argv=[str(file),str(u)]+(['base109','bundle']if job=='cross'else ['bundle']if job=='contracts'else [])
    # These forked workers resolve their functions in __main__. Keep a local
    # reference to our verifier and bind its reference directory before exec.
    check_files=verify
    ns=globals()
    ns.update(__file__=str(file),target=target)
    exec(compile(head+"if __name__=='__main__':"+main,str(file),'exec'),ns)
    if job=='effort':return
    check_files(job,target)
def verify(job,target,root=P):
    assert (target/(job+'-Codex.json')).exists()
    for p in target.glob((job+'-Codex.*')):
        assert p.read_bytes()==(root/p.name).read_bytes(),p.name
    if job=='contracts':
        for p in target.glob('dialogue-Codex.*'):assert p.read_bytes()==(root/p.name).read_bytes()
if __name__=='__main__':run(sys.argv[2],Path(sys.argv[1]))
