"""Measure the two edits separately and together. Run denials with an available second message."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"selection-Codex.py"))
T=S["T"]
E=S["R"]["E"]
B=runpy.run_path(str(HERE/"boundaries-Codex.py"))
NAMES=("u58","g","f","gf")


def build(src,arm):
    if arm=="u58":return src
    if arm=="gf":return S["build"](src,arm)
    line=lambda body:next(x for x in body.splitlines(True) if "if re.fullmatch(PAY_VETO,text.strip()" in x)
    full=S["build"](src,"gf")
    if arm=="f":return T["once"](full,line(full),"")
    assert arm=="g"
    v=T["build"](src,"v")
    return T["once"](v,line(v),line(full))


def make(root):
    raw=(T["F"]/"agent_v58.py").read_text()
    assert T["H"](raw)==S["PIN"]
    return T["B"]["save"](root/"arms",dict(base=T["B"]["control"](),**{k:build(raw,k) for k in NAMES}))


def run(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert T["H"](path.read_text())==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=E["F"]["load"](str(path))
    # Vary prior protection independently of presence of an approval duty.
    cls=pair[0].Loom
    held={}
    old=cls.reply_holds
    def check(ep,reply):
        ep.process=[{}]*count
        ep.pay_term=term
        ep.mandate=mandate
        return old(ep,reply)
    cls.reply_holds=check
    try:
        for count,term,mandate in product((0,1,2),(None,(399,False)),("","hold","stop")):
            item=B["probe"](pair)
            held[f"{count}/{term is not None}/{mandate}"]=item["answers"]
            schemas=item["output"]
    finally:cls.reply_holds=old
    rooms=S["R"]["run"](job)[1]
    return arm,dict(held=held,schemas=schemas,**rooms)


def main(root):
    data={}
    with ProcessPoolExecutor(3) as pool:
        for arm,panels in pool.map(run,[(root,k) for k in NAMES]):
            if arm=="u58":baseline=panels
            out=data[arm]={}
            for label,rows in panels.items():
                ref=baseline[label]
                if label in ("1","2"):
                    state=E["compare"](rows,ref)
                    out[label]=state
                    print(arm,label,state["by"]["total"],file=sys.stderr,flush=True)
                else:
                    out[label]={k:v for k,v in rows.items() if v!=ref[k]}
                    if label=="held":
                        expected=["1/False/"] if "g" in arm else []
                        assert list(out[label])==expected
                        for k in expected:
                            assert {x for x in rows[k] if ref[k][x]!=rows[k][x]}=={"1/"+v for v in B["VETO"]}
                    else:assert len(out[label])==(2 if "f" in arm else 0)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    print(json.dumps(make(root) if "--make" in sys.argv else main(root),sort_keys=True))
