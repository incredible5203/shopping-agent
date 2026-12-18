"""Cross the five real dispatch changes on every subset. Include independent failure witnesses."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
BUILT = HERE.parent/"v35-build"
load = lambda name: runpy.run_path(str(BUILT/(name+"-Codex.py")))
C, E, S, Q = map(load, ("choice","entry","stock","terms"))
R = runpy.run_path(str(HERE/"restart-Codex.py"))
digest = lambda data: sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def probe(job):
    path, pin = job
    assert sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    agent = S["FIX"]["load"](str(path))
    panels = {}
    def add(group,key,row):
        faults = row.get("failures",row.get("faults",row["public"].get("errors")))
        assert faults is not None
        panels.setdefault(group,{})[key]=dict(errors=faults,public=row["public"])
    for route in ("direct","finish"):
        for name in ("fresh","generic","failed","held refusal","strict ceiling"):
            add("restart",name+"/"+route,R["exercise"](agent,name,route))
        for name in ("current_only","failed_contact","cancel_restart","delivered_delay","veto_then_repeat",
                     "label","renewed_after_veto","cancel_payment","prepared_then_locked"):
            for action in (route,"swap_"+route):
                add("stock",name+"/"+action,S["exercise"](agent,1,S["HISTORIES"][name],action))
        for key,spec in C["plans"]().items():
            if key.split("/")[0] in ("unhandled","long") and key.split("/")[1] in ("ordinary","hold","stop","late waiver"):
                add("choice",key+"/"+route,C["run"](agent,spec,route))
        for note in ("neutral","unclosed","quoted and real"):
            for reply in ("none","partial","failed","waiver"):
                r = Q["one"](agent,note,reply,"under",0,"buy" if route=="direct" else route)
                add("relay",note+"/"+reply+"/"+route,r)
    for name,spec in E["cases"]().items():
        add("entry",name,E["run"](agent,name,spec,False))
    return path.stem,panels


def compare(root,manifest):
    pins = json.loads(manifest.read_bytes())
    output, records = {}, {}
    def ref(row):
        h = digest(row)[:20]
        assert records.setdefault(h,row)==row
        return h
    with ProcessPoolExecutor(3) as pool:
        for name,panels in pool.map(probe,[(root/(n+".py"),v) for n,v in pins["trials"].items()]):
            if name=="base": base=panels
            summary = {}
            for group,rows in panels.items():
                prior = base[group]
                assert prior.keys() == rows.keys()
                fixed, added, changed = [], [], []
                for key,r in rows.items():
                    old = prior[key]
                    if old["errors"] and not r["errors"]: fixed.append(key)
                    if set(r["errors"])-set(old["errors"]): added.append(key)
                    if not old["errors"] and r["public"] != old["public"]: changed.append(key)
                summary[group] = dict(cases=len(rows),clean=sum(not r["errors"] for r in rows.values()),
                    fixed=fixed,added=added,protected=changed,signature=digest(rows),
                    changes={k:ref(r) for k,r in rows.items() if name=="base" or r!=prior[k]})
                assert not added and not changed, (name,group,added,changed)
            output[name] = dict(sha256=pins["trials"][name]["sha256"],panels=summary)
            print(name,[v["clean"] for v in summary.values()],file=sys.stderr,flush=True)
    return dict(arms=output,records=records)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=1))
