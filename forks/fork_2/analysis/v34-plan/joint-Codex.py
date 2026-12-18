"""Link all selected and rollback combinations through the same independent action checks."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json, runpy, sys

HERE = Path(__file__).resolve().parent
load = lambda name: runpy.run_path(str(HERE/(name+"-Codex.py")))
C, S, D, I = map(load, ("choice-trace","stock-language","seller","intake"))
X = S["S"]["X"]
digest = lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def trial(job):
    path,pin = job
    assert sha256(path.read_bytes()).hexdigest()==pin["sha256"]
    agent = S["F"]["load"](str(path))
    out = {}
    def add(panel,name,errors,public):
        out.setdefault(panel,{})[name] = dict(errors=errors,public=public)
    for case in C["cases"]():
        for route in C["W"]["ROUTES"]:
            row = C["exercise"](agent,case,route)
            add("choice",case[0]+"/"+route,[] if row["correct"] else ["receipt or edit"],
                {k:v for k,v in row.items() if k!="states"})
    for offered in (False,True):
        for case in X["SCRIPTS"]:
            for route in ("buy","finish","swap"):
                row = X["episode"](agent,offered,case,route)
                add("cross",str(int(offered))+"/"+case+"/"+route,row["faults"],
                    {k:v for k,v in row.items() if k!="states"})
    for case,(answers,allowed) in S["SPEECH"].items():
        for route in ("buy","finish"):
            row = S["one"](agent,answers,route,allowed)
            add("stock",case+"/"+route,row["faults"],row["public"])
    for case,spec in I["controls"]().items():
        row = I["dispatch"](agent,spec)
        add("intake",case,row["faults"],I["untraced"](row))
    for group in D["EVENTS"]:
        for answer in ("none","waiver","failed waiver"):
            row = D["path"](agent,group,"under",0,"finish",answer,"race")
            add("store",group+"/"+answer,row["errors"],row["public"])
    for event in ("stock","price"):
        for case in ("stop_pay","preference_edit","stop_edit","preference_full","revoke",
                     "long_preference","delivered_preference","cancel_full","cancel_edit","cancel"):
            for route in ("swap","finish"):
                row = S["B"]["replay"](agent,"vase","race",S["S"]["PANEL"][case],route,15,event)
                add("rights",event+"/"+case+"/"+route,row["faults"],row["public"])
    return path.stem,out


def run(root,manifest):
    pins = json.loads(manifest.read_bytes())
    allpins = dict(pins["trials"],**pins["components"])
    out,legend = {},{}
    def ref(r):
        key = digest(r)[:20]
        assert legend.setdefault(key,r)==r
        return key
    with ProcessPoolExecutor(3) as pool:
        for name,data in pool.map(trial,[(root/(n+".py"),v) for n,v in allpins.items()]):
            if name=="base": base = data
            report = {}
            for panel,rows in data.items():
                refset = base[panel]
                assert rows.keys()==refset.keys()
                def diff(test):
                    return [k for k,r in rows.items() if test(refset[k],r)]
                report[panel] = dict(cases=len(rows),passed=sum(not r["errors"] for r in rows.values()),
                    gains=diff(lambda a,b:a["errors"] and not b["errors"]),
                    lost=diff(lambda a,b:not a["errors"] and b["errors"]),
                    new=diff(lambda a,b:set(b["errors"])-set(a["errors"])),
                    protected=diff(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
                    sha256=digest(rows),records={k:ref(v) for k,v in rows.items() if name=="base" or v!=refset[k]})
            out[name]=dict(pin=allpins[name],panels=report)
            print(name,[r["passed"] for r in report.values()],
                  sum(len(v[k]) for v in report.values() for k in ("lost","new","protected")),file=sys.stderr,flush=True)
    return dict(arms=out,records=legend)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),separators=(",",":")))
