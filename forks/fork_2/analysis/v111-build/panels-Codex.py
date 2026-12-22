"""Run approved histories on an exact copy of the build, directing new outputs to scratch."""
import sys, json, hashlib
from pathlib import Path
build_dir=Path(__file__).resolve().parent
plan_dir=build_dir.parent/'v111-plan'
q=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
assert hashlib.sha256((q/'arms/joint.py').read_bytes()).hexdigest()=='b3c0c91711b62d331cc4fcda164b80002a643b60511efcb70a060b647209fac3'
assert mode in ('full','products','contracts')
original=plan_dir/(mode+'-Codex.py')
src=original.read_text()
sys.argv=[str(original),str(q),'joint']+sys.argv[3:]
if mode=='products':
    src=src.replace("evaluate(q,'guard')","evaluate(q,'joint')").replace("target=J/","target=q/")
    sys.argv.append('--capture')
elif mode=='full':
    src=src.replace("(J/f'full-","(q/f'full-")
else:
    src=src.replace("(J/'dialogue-","(root/'dialogue-").replace("(J/'contracts-","(root/'contracts-")
__file__=str(original)
exec(compile(src,__file__,'exec'))
