"""Use the pinned v111 plan harnesses. Redirect only report destinations to scratch."""
import sys
from pathlib import Path

d = Path(__file__).resolve().parents[1]
q = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
assert mode in ('screen','revisions','approval','constraints','compat')
src = d/(mode+'-Codex.py')
body = src.read_text()
if mode=='compat':
    body=body.replace('9a15836e3a84bcaafaba5231aa9cd8c44bd203850b0d06d439eb28c06355a2c2',
                      'b3c0c91711b62d331cc4fcda164b80002a643b60511efcb70a060b647209fac3')
    body=body.replace('arms/guard.py','arms/joint.py')
    sys.argv=[str(src),str(q),sys.argv[3]]
elif mode=='constraints':
    body=body.replace("J/'constraints-Codex.json.xz'", "Path(sys.argv[1])/'constraints-Codex.json.xz'")
    body=body.replace("('base110','guard','together')","('base110','guard','joint')")
    sys.argv=[str(src),str(q)]
elif mode == 'approval':
    assert body.count("J/'approval-Codex.")==3
    body=body.replace("J/'approval-Codex.", "q/'approval-Codex.")
    sys.argv=[str(src),str(q),'base110','guard','joint']
elif mode == 'screen':
    assert body.count("(J/f'screen-{arm}") == 2
    body = body.replace("(J/f'screen-{arm}", "(q/f'screen-{arm}")
    sys.argv = [str(src), str(q), 'joint']
else:
    assert body.count('dst=J/(label') == 1
    body = body.replace('dst=J/(label', 'dst=Path(sys.argv[2])/(label')
    sys.argv = [str(src), 'combined', str(q), 'base110', 'guard', 'literal', 'bounds', 'joint']
__file__ = str(src)
exec(compile(body, __file__, 'exec'))
