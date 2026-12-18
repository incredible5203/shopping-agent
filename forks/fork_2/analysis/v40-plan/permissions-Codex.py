"""Preserve historical oracles. Count every intermediate dispatch and each lost success."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v39-plan"
K=runpy.run_path(str(HERE/"buyers-Codex.py"))
P=K["P"]
F=P["F"]
prior=json.loads((OLD/"revision-Codex.json").read_bytes())
groups=dict(prior["groups"],kettle=K["buyers"]())
do={g:P["H"]["exercise"] for g in groups}
do.update(independent=P["exercise"],second=P["exercise"],kettle=K["exercise"])
digest=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def evaluate(path):
    agent=F["load"](str(path))
    data={g:{k+"/"+r:do[g](agent,s,r) for k,s in tests.items() for r in ("direct","finish")} for g,tests in groups.items()}
    return json.loads(json.dumps(data))


def compare(base,rows):
    assert base.keys()==rows.keys()
    def which(test):return [k for k,x in rows.items() if test(base[k],x)]
    def total(key):return sum(r["public"][key] for r in rows.values())
    def work(r):return [r["public"][k] for k in ("steps","models","cost")]
    return dict(cases=len(rows),clean=sum(not x["errors"] for x in rows.values()),
          orders=sum(bool(x["public"]["receipt"]) and not x["errors"] for x in rows.values()),
          charges=which(lambda a,b:"unauthorized charge" in b["errors"]),
          edits=which(lambda a,b:"unauthorized edit" in b["errors"]),
          writes=sum(sum(r["public"]["writes"].values()) for r in rows.values()),
          steps=total("steps"),models=total("models"),cost=round(total("cost"),7),
          lost=which(lambda a,b:not a["errors"] and b["errors"]),
          new=which(lambda a,b:set(b["errors"])-set(a["errors"])),
          protected=which(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
          more=which(lambda a,b:any(x<y for x,y in zip(work(a),work(b)))),
          contacts=which(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
          fixed=which(lambda a,b:a["errors"] and not b["errors"]),
          residual={k:x["errors"] for k,x in rows.items() if x["errors"]},digest=digest(rows))


def run(paths):
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v39.py").read_bytes()
    reports,records={},{}
    with ProcessPoolExecutor(3) as pool:
        for path,data in zip(paths,pool.map(evaluate,paths)):
            if not reports:
                base=data
                for g,v in prior["arms"]["u38"].items():assert v["rows"]==base[g],g
            trial=reports[path.stem]=dict(sha256=sha256(path.read_bytes()).hexdigest(),groups={})
            for g,rows in data.items():
                res=trial["groups"][g]=compare(base[g],rows)
                refs=res["refs"]={}
                for k,v in rows.items():
                    if data is not base and v==base[g][k]:continue
                    refs[k]=h=digest(v)[:20]
                    assert records.setdefault(h,v)==v
            print(path.stem,[(r["clean"],len(r["lost"]),len(r["new"])) for r in trial["groups"].values()],file=sys.stderr)
    return dict(groups=groups,arms=reports,records=records)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
