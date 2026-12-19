"""Independent dialogue interventions at note_reply. Preserve every original store oracle."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import sys,runpy,json

A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v50-build/independent-Codex.py"))
F=I["I"]
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def measure(source,policy):
    pair=F["SHOP"]["load"](str(source))
    F["exercise"].__globals__.update(PRICE=I["ITEMS"],CASES=I["CASES"])
    cls=pair[0].Loom
    old=cls.note_reply
    def reply(ep,*args,**kwargs):
        prior=ep.mandate
        cap=getattr(ep,"pay_term",None)
        result=old(ep,*args,**kwargs)
        if "s" in policy and prior=="stop":ep.mandate=prior
        if "h" in policy and prior=="hold" and not ep.mandate:ep.mandate=prior
        if "t" in policy and cap and not getattr(ep,"pay_term",None):ep.pay_term=cap
        return result
    if policy:cls.note_reply=reply
    try:return {k:F["exercise"](pair,*params) for k,params in I["keys"]().items()}
    finally:cls.note_reply=old


def compare(rows,base):
    flags={}
    by={}
    for k,row in rows.items():
        prev=base[k]
        now,old=row["public"],prev["public"]
        for key in ["total",k.split("/")[0]]:
            s=by.setdefault(key,Counter())
            s.update(row["errors"])
            s.update(cases=1,correct=not row["errors"],valid=bool(now["receipt"]) and not row["errors"])
        for name,test in dict(gain=prev["errors"] and not row["errors"],loss=not prev["errors"] and row["errors"],
                              worse=set(row["errors"])-set(prev["errors"]),extra=now["steps"]>old["steps"],
                              dialogue=now["messages"]!=old["messages"]).items():
            if test:flags.setdefault(name,[]).append(k)
    return dict(by=by,flags=flags,digest=H(rows),changes={k:v for k,v in rows.items() if v!=base[k]})


def main(root):
    ref=json.loads((A/"v50-build/independent-Codex.json").read_bytes())["rows"]["v50"]["store"]
    test=json.loads((A/"v56-plan/controls-Codex.json").read_bytes())["frozen"]["summary"]["store"]
    assert H(ref)==test["digest"] and len(ref)==672
    out={}
    for arm,policy in (("u56",""),("kp",""),("kp","s"),("kp","h"),("kp","t"),("kp","sht")):
        path=root/"arms"/(arm+".py")
        rows=measure(path,policy)
        data=compare(json.loads(json.dumps(rows)),ref)
        if not policy:assert data["digest"]==test["digest"]
        out[arm+policy]=data
        print(arm,policy,data["by"]["total"],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
