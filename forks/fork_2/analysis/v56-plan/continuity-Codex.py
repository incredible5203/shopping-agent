"""Retain the complete product, interview, reply and operator oracles."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json

A=Path("forks/fork_2/analysis")
C=runpy.run_path(str(A/"v55-plan/continuity-Codex.py"))
H=C["H"]


def main(root):
    ref=json.loads((A/"v55-plan/continuity-Codex.json").read_bytes())
    original=ref["operations"]["u54"]["rows"]|ref["operations"]["ustnr"]["rows"]
    loader=C["S"]["load"]
    ops=C["V"]["explore"]
    ops.__globals__.update(SHOP=dict(load=lambda folder,k:loader(folder,"u55" if k=="u53" else k)),MODES=("u53","c"))
    result=ops(root)
    assert H(result["u53"]["rows"])==H(original)
    assert len(original)==160 and result["c"]["rows"]=={} and not result["c"]["lost"]
    old=C["M"]["old"](root,"c")
    retained=C["C"]["one"]((root,"c"))
    assert old==ref["notice"] and retained==ref["retained"]
    return dict(operations=result["c"]["counts"],notice=old,retained=retained)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
