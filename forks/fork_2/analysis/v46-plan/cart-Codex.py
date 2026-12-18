"""Verify old populated baskets and bound the effect of removing the same-context requirement."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
S=runpy.run_path(str(HERE/"sources-Codex.py"))
P=runpy.run_path(str(OLD/"continuity-Codex.py"))
I=runpy.run_path(str(HERE.parent/"v45-build/independent-Codex.py"))
I["setup"]()
T=I["pending"].__globals__
D=I["D"]


def run(path):
    agent=T["F"]["load"](str(path))
    reads={f"{kind}/{k}/{route}/{tight}":I["pending"](agent,kind,v,route,tight)
      for (k,v),kind,route,tight in product({"explicit":I["YES"],"no":"Do not pay.","foreign":I["NAYS"]["driver"]}.items(),
            ("normal","pending","failed"),("direct","finish"),(False,True))}
    return dict(**P["run"](path),reads=reads)


def main(root,folder):
    sources=P["read"](HERE/"sources-Codex.json")
    paths={}
    for k in ("u45","bc"):
        p=paths[k]=root/(k+".py")
        assert sha256(p.read_bytes()).hexdigest()==sources["trials"][k]["sha256"]
    folder.mkdir(exist_ok=False)
    t=S["once"](paths["bc"].read_text(),"self.print_turn[1],self.approval_context(),self.cart_at)",
              "self.print_turn[1],self.print_turn[2],self.cart_at)")
    p=paths["ignore"]=folder/"ignore.py"
    p.write_text(t)
    earlier=P["read"](OLD/"continuity-Codex.json")["panels"]
    independent=P["read"](HERE.parent/"v45-build/independent-Codex.json")["panels"]
    with ProcessPoolExecutor(3) as pool:
        results=dict(zip(paths,pool.map(run,paths.values())))
    panels={}
    for name in results["u45"]:
        prior=independent[name] if name=="reads" else earlier[name]
        old=results["u45"][name]
        assert D(old)==D({**prior["u44"]["rows"],**prior["rcg"]["rows"]})
        for k,r in results.items():
            current=r[name]
            changes={i:[old[i],v] for i,v in current.items() if old[i]!=v}
            panels.setdefault(name,{})[k]=dict(**I["compare"]("reads",current,old),changed=changes)
    return dict(panels=panels,diagnostic=sha256(p.read_bytes()).hexdigest())


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
