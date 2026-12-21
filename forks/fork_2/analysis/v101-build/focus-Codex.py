"""Use the v97 fixtures and arm-independent contracts for a fresh v101 run."""
from pathlib import Path
import runpy,sys,subprocess
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
I=runpy.run_path(str(J/'implement-Codex.py'))
q=Path(sys.argv[1])
d=q/'history-driver'
assert I['sha']((q/'arms/renew101.py').read_bytes())==I['PIN']
body=(B/'weaving-Codex.py').read_text().replace('pair97','renew101')
body=body.replace("J=Path(__file__).resolve().parent","J=Path("+repr(str(B))+").resolve()")
body=body.replace("read,sha=I['read']",f"I['PIN']='{I['PIN']}'\nread,sha=I['read']")
(d/'weaving-Codex.py').write_text(body)
shell=(B/'focus-Codex.sh').read_text().replace('pair97','renew101').replace('B97=$a/v97-build','B97='+str(d))
(d/'focus.sh').write_text(shell)
subprocess.run(['bash',d/'focus.sh',q],check=True)
