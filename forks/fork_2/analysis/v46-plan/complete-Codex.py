"""Replay all eight subsets of J, K and H, including every exclusion edge."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"dialogue-Codex.py"))
I,D,read,compare=(X[k] for k in ("I","D","read","compare"))
R=runpy.run_path(str(HERE.parent/"v42-plan/retry-Codex.py"))


def runner(path):
    out=I["run"](path)
    S=I["run"].__globals__["S"]
    for n,spec in specs.items():
        S["run"].__globals__["data"]=spec
        out[n]=S["run"](path)
    agent=R["F"]["load"](str(path))
    out["retry"]={f"{i}/{n}/{route}":R["test"](agent,seq,n,route)
        for i,seq in sets.items() for n,route in product((4,6,18),("direct","finish"))}
    return out


def verify(n,base):
    if n.endswith("_sorted"):
        expected=read(n.removesuffix("_sorted"),HERE)["arms"]["u45"]["rows"]
        common=lambda rows:{i:{k:v for k,v in r.items() if k!="turns"} for i,r in rows.items()}
        assert common(base)==common(expected)
        return
    if n in ("counter","scope","wording"):old=read(n,HERE)
    else:
        f="contacts" if n=="retry" else "independent" if n in ("pre","duties","reads") else "dialogue"
        old=read(f,HERE)[n]
    assert D(base)==old["arms"]["u45"]["digest"],n


def edges(n,rows):
    out={}
    for k,data in rows.items():
        if k=="u45":continue
        for part in k:
            parent=k.replace(part,"") or "u45"
            t=compare(n,data,rows[parent])
            out[parent+"+"+part]={x:t[x] for x in ("lost","added","protected","wins")}
    assert len(out)==12
    return out


def main(root,pins):
    global sets,specs
    I["setup"]()
    sets=read("contacts")["extra_inputs"]
    specs={}
    for n in ("strict","boundaries","fresh"):
        prior=read(n)
        specs[n]={k:prior[k] for k in ("products","inputs")}
    # Message order can change the text assembled by spoken(). Retain the original
    # constructor order and independently exercise the alphabetical permutation.
    specs["counter"]=runpy.run_path(str(HERE/"counterexamples-Codex.py"))["data"]()
    for n in ("scope","wording"):
        suite=runpy.run_path(str(HERE/(n+"-Codex.py")))
        raw=read(n,HERE)
        cases={i:{**v,"turns":suite["CASES"][i.split("/",1)[1]][2:]} for i,v in raw["inputs"].items()}
        specs[n]=dict(inputs=cases,products=raw["products"])
    for n in ("counter","scope","wording"):
        original=read(n,HERE)
        sorted_keys={k:original[k] for k in ("products","inputs")}
        assert D(specs[n])==D(sorted_keys)
        specs[n+"_sorted"]=sorted_keys
    specs["unseen"]=runpy.run_path(str(HERE/"unseen-Codex.py"))["inputs"]()
    keys=[k for k in pins["trials"] if k!="base"]
    paths=[root/(k+".py") for k in keys]
    for k,p in zip(keys,paths):assert sha256(p.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    with ProcessPoolExecutor(5) as pool:
        results=dict(zip(keys,pool.map(runner,paths)))
    X["describe"].__globals__.update(selected=pins["selected"],verify=verify)
    out={}
    for n in results["u45"]:
        rows={k:v[n] for k,v in results.items()}
        out[n]=X["describe"](n,rows)
        out[n]["edges"]=edges(n,rows)
        print(n,[(k,r["clean"],len(r["lost"]),len(r["added"])) for k,r in out[n]["arms"].items()],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())),sort_keys=True))
