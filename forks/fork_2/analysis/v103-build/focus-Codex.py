"""Use the v97 fixtures and arm-independent contracts for a fresh v103 run."""
from pathlib import Path
import runpy,sys,subprocess
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
I=runpy.run_path(str(J/'implement-Codex.py'))
q=Path(sys.argv[1])
d=q/'history-driver'
assert I['sha']((q/'arms/rights103.py').read_bytes())==I['PIN']
body=(J/'weaving-Codex.py').read_text()
body=body.replace("J=Path(__file__).resolve().parent","J=Path("+repr(str(J))+").resolve()")
(d/'weaving-Codex.py').write_text(body)
shell=(B/'focus-Codex.sh').read_text().replace('pair97','rights103').replace('B97=$a/v97-build','B97='+str(d))
shell=shell.replace('python3 -IB "$B97/studies-Codex.py" "$q" panels rights103',f'python3 -IB "{J}/panels-Codex.py" "$q"')
(d/'focus.sh').write_text(shell)
subprocess.run(['bash',d/'focus.sh',q],check=True)
