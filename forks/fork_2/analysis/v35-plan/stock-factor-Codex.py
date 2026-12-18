"""Cross the later veto reader with all three initial continuation behaviors."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"stock-veto-Codex.py"))
T,B,S=[X[k] for k in ("T","B","S")]
read=lambda suffix:json.loads((HERE/("stock"+suffix+"-Codex.json")).read_bytes())


def execute(path):
    agent=T["F"]["load"](str(path))
    out=dict(build=B["panel"](agent),new=T["panel"](agent),veto={})
    for name,(answers, edit, pay, *topic) in X["VETO"].items():
        prompts = [X["MORE"]]*(len(answers)-1) + [topic[0] if topic else X["CONFIRM"]]
        for event in ("stock","both"):
            for route in ("buy","finish","replace"):
                out["veto"][f"{event}/{name}/{route}"] = B["play"](agent,event,route,(answers,edit,pay),prompts)
    return path.stem,out


def run(root):
    pins=read("")
    snapshots=read("-stores")
    veto=read("-veto")
    plus=read("-veto-stores")
    room=(root/"room.py").read_text()
    assert B["pin"](root/"base.py")==pins["base"] and B["pin"](root/"room.py")==pins["room"]
    results={}
    with TemporaryDirectory() as work:
        paths={k:root/(k+".py") for k in ("base","room","b","e","c","be","bc","ec","bec")}
        for name,path in list(paths.items())[1:]:
            trial="x" if name=="room" else name+"x"
            text=S["apply"](room,parts="x") if name=="room" else path.read_text()
            paths[trial]=Path(work)/(trial+".py")
            paths[trial].write_text(X["extend"](text))
        assert paths["becx"].read_text()==X["apply"](room)
        assert B["pin"](paths["becx"])==veto["arms"]["plus"]["pin"]
        assert all(p.stat().st_size<900000 for p in paths.values())
        with ProcessPoolExecutor(max_workers=2) as pool:
            for name,data in pool.map(execute,paths.values()):
                if name=="base":
                    base=data
                out=results[name]=dict(pin=B["pin"](paths[name]))
                if name in pins:
                    assert out["pin"]==pins[name]
                for group,rows in data.items():
                    key="plus" if name=="becx" else name
                    ref=veto if group=="veto" else plus if name=="becx" else snapshots
                    if key in ref["arms"]:
                        def table(k):
                            record=ref["arms"][k]
                            return (record if group=="veto" else record[group])["rows"]
                        old={**table("base"),**table(key)}
                        assert rows=={k:ref["records"][v] for k,v in old.items()}
                    info=out[group]=T["summarize"](base[group],rows)
                    info["sha256"]=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
                    info["cases"]=len(rows)
                    assert not any(info[k] for k in ("new","losses","lost_edits","lost_receipts","more","changed_success","contacts_changed")), (name,group)
                print(name,[v["clean"] for k,v in out.items() if k!="pin"],file=sys.stderr,flush=True)
    return results


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,separators=(",",":")))
