"""Run unchanged prior case and scoring logic on the candidate in scratch."""
from pathlib import Path
import sys,json,hashlib
K=Path(__file__).resolve().parent
D=K.parent/'v111-plan'
q=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
assert mode in ('screen','revisions','constraints','approval','compat','products','full','contracts')
arm=sys.argv[4] if len(sys.argv)>4 else 'paired'
assert arm in ('paired','selected','selected-only','selected-pause','selected-read')
meta=json.loads((q/'meta.json').read_bytes())
assert hashlib.sha256((q/f'arms/{arm}.py').read_bytes()).hexdigest()==meta[arm]['sha256']
source=D/(mode+'-Codex.py')
body=source.read_text()
argv=[str(source),str(q)]
if mode=='compat':
    body=body.replace('9a15836e3a84bcaafaba5231aa9cd8c44bd203850b0d06d439eb28c06355a2c2',meta[arm]['sha256']).replace('arms/guard.py','arms/paired.py')
    argv.append(sys.argv[3])
elif mode=='approval':
    body=body.replace("J/'approval-Codex.", "q/'approval-Codex.")
    argv+=['base110','base','paired']
elif mode=='screen':
    body=body.replace("(J/f'screen-{arm}", "(q/f'screen-{arm}")
    argv.append('paired')
elif mode=='revisions':
    body=body.replace('dst=J/(label','dst=Path(sys.argv[2])/(label')
    argv=[str(source),'combined',str(q),'base110','base','paired']
elif mode=='constraints':
    body=body.replace("J/'constraints-Codex.json.xz'", "Path(sys.argv[1])/'constraints-Codex.json.xz'").replace("('base110','guard','together')","('base110','base','paired')")
elif mode=='products':
    body=body.replace("evaluate(q,'guard')",f"evaluate(q,'{arm}')").replace('target=J/','target=q/')
    argv+=['paired','--capture']
elif mode=='full':
    body=body.replace("(J/f'full-","(q/f'full-")
    argv.append('paired')
else:
    body=body.replace("(J/'dialogue-","(root/'dialogue-").replace("(J/'contracts-","(root/'contracts-")
    argv.append('paired')
body=body.replace('arms/paired.py',f'arms/{arm}.py').replace("'base','paired'",repr('base')+','+repr(arm))
sys.argv=[arm if v=='paired'else v for v in argv]
__file__=str(source)
exec(compile(body,__file__,'exec'))
