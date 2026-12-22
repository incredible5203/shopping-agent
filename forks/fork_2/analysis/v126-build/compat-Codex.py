"""Give the legacy non-Loom test double the real inherited Runtime.bag forwarding method."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(J/'implement-Codex.py'))
source=A/'v111-plan/compat-Codex.py'
body=source.read_text().replace('arms/guard.py','arms/selected.py')
body=body.replace(runpy.run_path(str(source))['pin'],I['PIN'])
mark="    g=runpy.run_path(str(A/'v54-plan/gates-Codex.py'))"
setup=r'''
    if test=='independent':
        probe=(K/'held_check.py').read_text()
        anchor='class Probe:'
        assert probe.count(anchor)==1
        file=scratch/'held_check.py'
        file.write_text(probe.replace(anchor,anchor+'\n    bag = m.Runtime.bag'))
        mark='here / (test + ".py")'
        assert original.count(mark)==1
        original=original.replace(mark,'(Path('+repr(str(file))+') if test=="held_check" else '+mark+')')
'''
assert body.count(mark)==1
body=body.replace(mark,"    code=code.replace(anchor,anchor+"+repr(setup)+")\n"+mark)
exec(compile(body,str(source),'exec'),dict(__name__='__main__',__file__=str(source)))
