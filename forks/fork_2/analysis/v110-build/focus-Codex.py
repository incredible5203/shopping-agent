"""Use the v97 fixtures and arm-independent contracts for a fresh v110 run."""
from pathlib import Path
import runpy,sys,subprocess
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
I=runpy.run_path(str(J/'implement-Codex.py'))
q=Path(sys.argv[1])
d=q/'history-driver'
assert I['sha']((q/'arms/bundle110.py').read_bytes())==I['PIN']
body=(J/'weaving-Codex.py').read_text()
body=body.replace("J=Path(__file__).resolve().parent","J=Path("+repr(str(J))+").resolve()")
(d/'weaving-Codex.py').write_text(body)
shell=(B/'focus-Codex.sh').read_text().replace('pair97','bundle110').replace('B97=$a/v97-build','B97='+str(d))
shell=shell.replace('python3 -IB "$B97/studies-Codex.py" "$q" panels bundle110',f'python3 -IB "{J}/panels-Codex.py" "$q"')
shell=shell.replace('python3 -IB "$B97/studies-Codex.py" "$p" "$n" >', '''(if test "$n" = coastal;then
 python3 -IB "forks/fork_2/analysis/v110-build/coastal-Codex.py" "$p" --run
else python3 -IB "$B97/studies-Codex.py" "$p" "$n";fi) >''')
shell=shell.replace('for n in shops dialogue','for n in dialogue')
shell=shell.replace('for n in dialogue;do\n',f'python3 -IB "{J}/orchard-Codex.py" "$p"\nfor n in dialogue;do\n')
(d/'focus.sh').write_text(shell)
subprocess.run(['bash',d/'focus.sh',q],check=True)
