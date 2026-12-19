"""Protect existing price and approval decisions and compare both completion sites."""
from pathlib import Path
import runpy,sys,json
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"recheck-Codex.py"))
T=R["T"]
PIN=T["PIN"]
A=T["A"]
S=runpy.run_path(str(A/"v51-build/independent-Codex.py"))
ARMS=("vd","vf","gd","gf")


def build(src,arm):
    if arm not in ("gd","gf"):
        return R["build"](src,arm) if arm=="vf" else T["build"](src,arm)
    s=R["build"](src,"vf" if arm=="gf" else "vd")
    return T["once"](s,"text.strip(),re.I) and self.order_approval_steps():return text",
      "text.strip(),re.I) and len(self.process)==1 and not self.mandate and not getattr(self,'pay_term',None) and self.order_approval_steps():return text")


def make(root):
    raw=(T["F"]/"agent_v58.py").read_text()
    assert T["H"](raw)==PIN
    arms=dict(base=T["B"]["control"](),u58=raw)
    for arm in ARMS:arms[arm]=build(raw,arm)
    return T["B"]["save"](root/"arms",arms)


def play(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert T["H"](path.read_text())==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    ag=S["FIX"]["F"]["load"](str(path))
    rows={key:S["play"](ag,*v) for key,v in S["cases"]().items()}
    ref=json.loads((A/"v51-build/independent-Codex.json").read_bytes())["rows"]["v51"]
    changes={k:x for k,x in json.loads(json.dumps(rows)).items() if x!=ref[k]}
    if arm=="u58":assert not changes
    return arm,changes


def run(job):return R["run"](job)


def test(root):
    out={}
    with ProcessPoolExecutor(4) as pool:
        for arm,changes in pool.map(play,[(root,k) for k in ("u58",*ARMS)]):
            print(arm,"lantern",len(changes),file=sys.stderr,flush=True)
            out[arm]=dict(lantern=changes)
        for arm,panels in pool.map(run,[(root,k) for k in ("u58",*ARMS)]):
            if arm=="u58":baseline=panels
            for key,rows in panels.items():
                rec=R["E"]["compare"](rows,baseline[key])
                out[arm][key]=rec
                print(arm,key,rec["by"]["total"],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    print(json.dumps(make(root) if "--make" in sys.argv else test(root),sort_keys=True))
