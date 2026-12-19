"""Keep the v50 oracles, including earlier failing expectations. Compare each subset per history."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
W=A/"v50-plan"
read=lambda p:json.loads(p.read_bytes())
H=lambda p:sha256(p.read_bytes()).hexdigest()
GROUPS={"focused":"amounts,limits,extra_limits,installed","dispatch":"independent,new,delay,entry,additional,opening,challenge",
        "previous":"store,trace,fresh,delivery,extra,product,boundary"}

def work(file):
    if mode in GROUPS:return X["work"]((file,GROUPS[mode].split(",")))
    if mode=="frozen":
        data=lib["run"](file)
        if file.stem=="u50":assert json.loads(json.dumps(data))==read(A/"v50-build/independent-Codex.json")["rows"]["v50"]
        return data
    return {mode:lib["work" if mode in ("replies","contrast") else "run"](file)}

def summary(data,key):
    result=X["X"]["summarize"]({("u48" if k=="u50" else k):v for k,v in data.items()},key)
    result["arms"]["u50"]=result["arms"].pop("u48")
    return result

def main(folder,name):
    global mode,X,lib
    mode=name
    if mode=="replies":sys.argv.append("--cross")
    if mode=="duty":sys.argv.append("--duty")
    if mode=="frozen":
        lib=runpy.run_path(str(A/"v50-build/independent-Codex.py"))
        X=lib["C"]["X"]
    elif mode in GROUPS:X=runpy.run_path(str(W/"compare-Codex.py"))
    else:
        lib=runpy.run_path(str(W/(("contact" if name=="duty" else name)+"-Codex.py")))
        X=lib["X"]
    m=read(folder/"sources.json")
    files={k:folder/"arms"/(k+".py") for k in m["trials"] if k!="base"}
    for k,path in files.items():assert H(path)==m["trials"][k]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        rows=dict(zip(files,pool.map(work,files.values()),strict=True))
    out={}
    base=read(W/(mode+"-Codex.json")) if mode!="frozen" else None
    for label in rows["u50"]:
        data={k:v[label] for k,v in rows.items()}
        s=out[label]=summary(data,m["selected"])
        if mode not in GROUPS and mode!="contrast" and label!="store":s["rows"]=data
        if base:
            ref=base[label] if mode in GROUPS else base
            assert s["arms"]["u50"]["digest"]==ref["arms"]["gp"]["digest"],label
        print(label,[(k,v["clean"],v["pay"],v["edit"],*[len(v["delta"][i]) for i in ("lost","added","protected","more","contacts")]) for k,v in s["arms"].items()],file=sys.stderr,flush=True)
    return out if mode in GROUPS or mode=="frozen" else out[mode]

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
