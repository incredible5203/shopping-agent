"""Controlled follow-ups on the selected combination. No installation or release qualification."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
S=runpy.run_path(str(HERE/"sources-Codex.py"))
C=runpy.run_path(str(HERE/"counterexamples-Codex.py"))
T=C["S"]
I=C["T"]
H=S["H"]
once=S["once"]


def trial(t,k):
    if "d" in k:
        a="                if self.cancelled_order and re.fullmatch(other+join+cancel+'|'+cancel+join+other,instruction):"
        t=once(t,a,"""                if re.fullmatch(other+join+cancel+'|'+cancel+join+other+'|'+cancel,instruction):
                    self.cancelled_order=words[:300]""")
    if "h" in k:
        a="            if self.cart_lines:\n                self.note_exclusions(words)"
        t=once(t,a,r"""            if limit=='' and self.mandate=='' and asking and isinstance(answer,dict) and answer.get('reply')==words and re.fullmatch(r'(?:please )?do not (?:pay|check out|place (?:the|my) order)',instruction):
                self.mandate='hold'
"""+a)
    return t


def run(p):
    rows={}
    for name,d in inputs.items():
        T["run"].__globals__["data"]=d
        rows[name]=T["run"](p)
    return rows


def main(file,folder):
    global inputs
    pin=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]["bc"]
    text=file.read_text()
    assert H(file.read_bytes())==pin["sha256"]
    folder.mkdir(exist_ok=False)
    paths={}
    manifest={}
    for k in ("bc","d","h","dh"):
        p=paths[k]=folder/(k+".py")
        raw=trial(text,k).encode()
        assert len(raw)<900000
        manifest[k]=dict(bytes=len(raw),sha256=H(raw))
        p.write_bytes(raw)
    assert trial(paths["h"].read_text(),"d")==trial(paths["d"].read_text(),"h")==paths["dh"].read_text()
    inputs=dict(unseen=C["U"]["inputs"](),counter=C["data"](),pre=I["inputs"]())
    for n in ("strict","boundaries","fresh"):
        raw=json.loads((OLD/(n+"-Codex.json")).read_bytes())
        inputs[n]={k:raw[k] for k in ("inputs","products")}
    with ProcessPoolExecutor(4) as pool:
        results=dict(zip(paths,pool.map(run,paths.values())))
    panels={}
    for name in inputs:
        before=results["bc"][name]
        for k,r in results.items():
            current=r[name]
            changes={i:[before[i],v] for i,v in current.items() if v!=before[i]}
            panels.setdefault(name,{})[k]=dict(**I["compare"]("pre",current,before),changes=changes)
    return dict(panels=panels,trials=manifest)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
