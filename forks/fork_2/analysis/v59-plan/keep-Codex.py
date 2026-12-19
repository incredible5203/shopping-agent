"""Recheck the narrower post-counterexample candidate against prior histories."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json

A=Path("forks/fork_2/analysis")
C=runpy.run_path(str(A/"v55-plan/continuity-Codex.py"))
H=C["H"]


def main(root,arm):
    ref=json.loads((A/"v55-plan/continuity-Codex.json").read_bytes())
    original=ref["operations"]["u54"]["rows"]|ref["operations"]["ustnr"]["rows"]
    loader=C["S"]["load"]
    ops=C["V"]["explore"]
    ops.__globals__.update(SHOP=dict(load=lambda folder,k:loader(folder,"u58" if k=="u53" else k)),MODES=("u53",arm))
    result=ops(root)
    assert H(result["u53"]["rows"])==H(original)
    assert len(original)==160 and result[arm]["rows"]=={} and not result[arm]["lost"]
    old=C["M"]["old"](root,arm)
    retained=C["C"]["one"]((root,arm))
    assert old==ref["notice"] and retained==ref["retained"]
    lib=runpy.run_path(str(A/"v56-plan/stores-Codex.py"))
    fixed={name:lib["check"]((root,arm,name))[2] for name in ("office","garden","cart","operations","sequence")}
    return dict(fixed=fixed,operations=result[arm]["counts"],notice=old,retained=retained)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
