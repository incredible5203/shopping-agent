"""Real dispatch on unchanged controls, fresh conversations and deliberately overbroad alternatives."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from hashlib import sha256
import sys,runpy,json

HERE=Path(__file__).resolve().parent
A=HERE.parent
OLD=A/"v46-plan"
S=runpy.run_path(str(HERE/"trials-Codex.py"))
C=runpy.run_path(str(OLD/"complete-Codex.py"))
I=runpy.run_path(str(A/"v46-build/independent-Codex.py"))
B=runpy.run_path(str(A/"v44-plan/strict-Codex.py"))
N=runpy.run_path(str(HERE/"cases-Codex.py"))
D,compare,read=C["D"],C["compare"],C["read"]
KEY=S["KEY"]


def setup():
    C["I"]["setup"]()
    specs={}
    for n in ("strict","boundaries","fresh"):
        prior=read(n)
        specs[n]={k:prior[k] for k in ("products","inputs")}
    specs["counter"]=runpy.run_path(str(OLD/"counterexamples-Codex.py"))["data"]()
    for n in ("scope","wording"):
        suite=runpy.run_path(str(OLD/(n+"-Codex.py")))
        raw=read(n,OLD)
        cases={i:{**v,"turns":suite["CASES"][i.split("/",1)[1]][2:]} for i,v in raw["inputs"].items()}
        specs[n]=dict(inputs=cases,products=raw["products"])
    for n in ("counter","scope","wording"):
        original=read(n,OLD)
        specs[n+"_sorted"]={k:original[k] for k in ("products","inputs")}
    specs["unseen"]=runpy.run_path(str(OLD/"unseen-Codex.py"))["inputs"]()
    C["runner"].__globals__.update(specs=specs,sets=read("contacts")["extra_inputs"])


def run(path):
    if mode=="prior":return C["runner"](path)
    out={"store":I["run"](path)}
    history=read("history",OLD)
    original=runpy.run_path(str(OLD/"history-Codex.py"))["CASES"]
    # Restore insertion order for spoken(), and test sorted fields separately.
    ordered={k:{**v,"turns":original[k[2:]][2:]} for k,v in history["inputs"].items()}
    assert D(ordered)==D(history["inputs"])
    for k,data in (("transfer",N["inputs"]()),("reversal",dict(products=history["products"],inputs=ordered)),
                   ("reversal_sorted",history)):
        B["run"].__globals__["data"]=data
        out[k]=B["run"](path)
    return out


def describe(name,rows,expected):
    base=rows["u46"]
    if expected:assert D(base)==expected,(name,D(base),expected)
    arms={}
    records={}
    edges={}
    for k,r in rows.items():
        stats=arms[k]=compare(name,r,base)
        stats["refs"]={}
        for i,v in r.items():
            if k!="u46" and v==base[i]:continue
            if mode=="prior" and k=="u46":continue
            h=D(v)[:20]
            assert records.setdefault(h,v)==v
            stats["refs"][i]=h
        if k not in ("u46","blanket","all"):
            for part in k:
                parent=k.replace(part,"") or "u46"
                test=compare(name,r,rows[parent])
                edges[parent+"+"+part]={x:test[x] for x in ("lost","added","protected","wins")}
    assert len(edges)==12
    return dict(records=records,arms=arms,edges=edges)


def main(root,pins):
    expected={}
    keys=[k for k in pins["trials"] if k!="base"]
    paths=[root/(k+".py") for k in keys]
    for k,p in zip(keys,paths):assert sha256(p.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    if mode=="prior":
        setup()
        expected={k:v["arms"]["jkh"]["digest"] for k,v in read("complete",OLD).items()}
    else:
        expected["store"]=read("independent",A/"v46-build")["arms"]["jkh"]["digest"]
        expected["reversal"]=read("history",OLD)["arms"]["jkh"]["digest"]
        for k in ("blanket","all"):
            f=root/(k+".py")
            expected_raw=S["edit"](paths[0].read_text(),k).encode()
            if not f.exists():
                with f.open("xb") as stream:stream.write(expected_raw)
            assert f.read_bytes()==expected_raw
            keys.append(k)
            paths.append(f)
    with ProcessPoolExecutor(5) as pool:
        results=dict(zip(keys,pool.map(run,paths)))
    out={}
    for n in results["u46"]:
        rows={k:v[n] for k,v in results.items()}
        out[n]=describe(n,rows,expected.get(n))
        print(n,[(k,r["clean"],len(r["lost"]),len(r["added"]),len(r["protected"])) for k,r in out[n]["arms"].items()],file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    mode=sys.argv[3]
    assert mode in ("prior","fresh")
    print(json.dumps(main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())),sort_keys=True))
