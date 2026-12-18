"""Cross all changes on five separate shops or instruction sets. No new grades."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import runpy,sys,json

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
H,P,U,L,S=map(load,("holdout","holdout-pairs","holdout-authority","choice-lamp","stock-check"))
E=("direct","finish")


def play(path):
    a=H["STORE"]["load"](str(path))
    def stationary(cases):
        return {f"{k}/{n}/{e}":H["exercise"](a,n,v,e) for n in (1,2)
                for k,v in cases(n).items() for e in E}
    panels=dict(stationery=stationary(H["cases"]),paired=stationary(P["contrasts"]),
        flask={k+"/"+e:U["exercise"](a,v,e) for k,v in U["cases"]().items() for e in E},
        scoop=S["SCOOP"]["exercise"](path),lamp=L["execute"](path))
    rows={group+"/"+k:(v.get("faults",v.get("errors",v.get("failures"))),v["public"])
          for group,series in panels.items() for k,v in series.items()}
    assert len(rows)==842 and all(isinstance(r[0],list) for r in rows.values())
    print(path.stem, [sum(not rows[g+"/"+k][0] for k in panel) for g,panel in panels.items()],file=sys.stderr)
    return path.stem,rows


def compare(directory,manifest):
    pins=manifest["trials"]
    tags=[k for k in pins if k!="base"]
    assert tags[:2]==["qrsec","room"] and len(tags)==17
    paths=[directory/(k+".py") for k in tags]
    assert all(sha256(p.read_bytes()).hexdigest()==pins[p.stem]["sha256"] for p in paths)
    with ProcessPoolExecutor(3) as pool:
        data=dict(pool.map(play,paths))
    base=data["qrsec"]
    assert data["room"]==base
    arms={}
    for tag,rows in data.items():
        assert rows.keys()==base.keys()
        groups={}
        for g in ("stationery","paired","flask","scoop","lamp"):
            part={k:v for k,v in rows.items() if k.startswith(g+"/")}
            groups[g]=dict(cases=len(part),clean=sum(not x[0] for x in part.values()),
                hash=sha256(json.dumps(part,sort_keys=True).encode()).hexdigest())
        arms[tag]=dict(groups=groups,improved=sum(bool(base[k][0]) and not f for k,(f,p) in rows.items()),
            new=[k for k,(f,p) in rows.items() if set(f)-set(base[k][0])],
            protected=[k for k,r in rows.items() if not base[k][0] and r!=base[k]])
    changes={}
    for left,old in list(data.items())[1:]:
        for right,new in list(data.items())[1:]:
            a,b=(set(t) if t!="room" else set() for t in (left,right))
            if not (a<b and len(b-a)==1):continue
            changes[left+"+"+next(iter(b-a))]=dict(gains=sum(bool(old[k][0]) and not f for k,(f,p) in new.items()),
                new=[k for k,(f,p) in new.items() if set(f)-set(old[k][0])],
                protected=[k for k,r in new.items() if not old[k][0] and r!=old[k]])
    assert len(changes)==32
    return dict(cases=len(base),arms=arms,edges=changes)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())),indent=1))
