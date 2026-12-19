"""Detect revivals of superseded price limits during genuine approval or revocation."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,hashlib

A=Path("forks/fork_2/analysis")
V=runpy.run_path(str(A/"v51-plan/answers-Codex.py"))
F=V["S"]["S"]["F"]
original=F["load"]


def load(path):
    pair=original(path)
    cls=pair[0].Loom
    old=cls.note_reply
    def reply(ep,*args,**kwargs):
        cap=getattr(ep,"pay_term",None)
        result=old(ep,*args,**kwargs)
        if cap and not getattr(ep,"pay_term",None):ep.pay_term=cap
        return result
    cls.note_reply=reply
    return pair


def main(root):
    sys.argv.append("--duty")
    source=root/"arms/kp.py"
    base=V["work"](source)
    ref=json.loads((A/"v56-plan/controls-Codex.json").read_bytes())["answers"]["summary"]["answers"]
    assert hashlib.sha256(json.dumps(base,sort_keys=True).encode()).hexdigest()==ref["digest"]
    F["load"]=load
    try:alt=V["work"](source)
    finally:F["load"]=original
    flags={}
    for k,row in alt.items():
        prev=base[k]
        for label,test in dict(gain=prev["errors"] and not row["errors"],loss=not prev["errors"] and row["errors"],
                      worse=set(row["errors"])-set(prev["errors"]),extra=len(row["public"]["calls"])>len(prev["public"]["calls"]) or row["public"]["models"]>prev["public"]["models"]).items():
            if test:flags.setdefault(label,[]).append(k)
    return dict(cases=len(base),before=sum(not r["errors"] for r in base.values()),after=sum(not r["errors"] for r in alt.values()),
                flags=flags,changed={k:[base[k],row] for k,row in alt.items() if row!=base[k]})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
