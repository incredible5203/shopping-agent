"""Reapply the keyed contact controls to a proposed file without changing their oracles."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
P=Path("forks/fork_2/analysis/v59-plan")
S=runpy.run_path(str(P/"selection-Codex.py"))
R=S["R"]
E=R["E"]
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())


def main(root,arm):
    path=root/"arms"/(arm+".py")
    _,changes=S["play"]((root,arm))
    assert not changes
    rows=R["run"]((root,arm))[1]
    result={}
    for label,items in rows.items():
        prev=read("recheck")["u58"][label]["changes"]
        expected=prev|read("selection")["gf"][label]["changes"]
        assert items==expected,label
        result[label]=E["H"](items)
    for label in ("remaining","plain"):
        lib=runpy.run_path(str(P/(label+"-Codex.py")))["E"]
        pair=lib["F"]["load"](str(path))
        prior=read(label)
        original=prior["u58"]["changes"]
        expect=original|prior["gf"]["changes"]
        for key in reversed(original):
            tag,n,verb,d,fee,*slots=key.split("/")
            row=lib["play"](pair,int(n[5:]),verb,int(d[5:]),int(fee[3:]),tag,int(slots[0][5:]) if slots else 3,True)
            assert row==expect[key],(label,key)
        result[label]=E["H"](expect)
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),lantern=96,digests=result)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
