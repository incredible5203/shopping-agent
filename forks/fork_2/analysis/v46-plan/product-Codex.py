"""Separate experiments on binding an optional value and avoiding a redundant lookup."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
S=runpy.run_path(str(HERE/"sources-Codex.py"))
P=runpy.run_path(str(OLD/"sources-Codex.py"))
H=S["H"]
once=S["once"]


def trial(raw,q):
    t=P["edit"](raw,"p")
    if not q:return t
    marker="                    heard=dict(needs=[dict(item=1,need=k+': '+v)])"
    t=once(t,marker,marker+"\n                    self.recovered_need=(k,v,self.msg_used)")
    before="        plan=self.value_template()\n        if not plan or self.left() < self.tail() + self.limits.value_room:"
    return once(t,before,"""        if numbers==[1] and (memo:=getattr(self,'recovered_need',None)) and memo[2]==self.msg_used and not swap and self.items[0].told==[memo[0]+': '+memo[1]] and not self.items[0].musts and any(self.buyable(i) and self.price_of(i)!=None and memo[:2] in self.prop_pairs(i,memo[0],True) for i in self.rows):return ''
"""+before)


def run(p):
    return study["run"](p)


def main(root,folder):
    global study
    folder.mkdir(exist_ok=False)
    sources={k:(root/(k+".py")).read_text() for k in ("u45","bc")}
    pins=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]
    for k,t in sources.items():assert H(t.encode())==pins[k]["sha256"]
    for key in ("p","q"):
        for name in ("u45","bc"):sources[name+key]=trial(sources[name],key=="q")
    paths={}
    manifest={}
    for key,s in sources.items():
        p=paths[key]=folder/(key+".py")
        p.write_text(s)
        manifest[key]=dict(bytes=len(s.encode()),sha256=H(s.encode()))
    result={}
    for name in ("products","optional"):
        study=runpy.run_path(str(OLD/(name+"-Codex.py")))
        PNL=study["P"]
        prior=PNL["read"](OLD/(name+"-Codex.json"))
        with ProcessPoolExecutor(4) as pool:
            rows=dict(zip(paths,pool.map(run,paths.values())))
        d=result[name]={}
        for key,data in rows.items():
            summary=PNL["stats"](data)
            if key in ("u45","u45p"):
                previous=prior["arms"]["rcg" if key=="u45" else "rcgp"]
                assert summary=={k:previous[k] for k in summary}
            base=rows["bc" if key.startswith("bc") and key!="bc" else "u45"]
            d[key]=dict(**summary,delta=PNL["compare"](base,data),
                resource=[round(sum(PNL["counts"](r)[j] for r in data.values()),7) for j in range(3)],
                changed={i:[base[i],v] for i,v in data.items() if v!=base[i]})
    return dict(panels=result,trials=manifest)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
