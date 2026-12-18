"""Recheck the original frozen relay and public entry paths without changing their oracle."""
from pathlib import Path
from hashlib import sha256
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v36-build"
L=runpy.run_path(str(OLD/"relay-Codex.py"))
PIN=json.loads((OLD/"relay-Codex.json").read_bytes())


def run(path):
    raw=path.read_bytes()
    agent=L["F"]["load"](str(path))
    panels=dict(relay={f"{k}/{r}/{limit}/{way}":L["relay"](agent,k,r,limit,way) for k in L["NOTES"]
                 for r in L["RESPONSES"] for limit in (L["TOTAL"]-1,L["TOTAL"]) for way in ("direct","finish")},
                pending={k:L["pending"](agent,k) for k in L["CASES"]})
    data=dict(sha256=sha256(raw).hexdigest(),panels={})
    for group,rows in panels.items():
        rows=json.loads(json.dumps(rows))
        prior={k:PIN["records"][h] for a in ("v35","v36") for k,h in PIN["arms"][a]["panels"][group]["records"].items()}
        assert rows.keys()==prior.keys()
        def select(fn):return [k for k,b in rows.items() if fn(prior[k],b)]
        data["panels"][group]=dict(cases=len(rows),clean=sum(not r["errors"] for r in rows.values()),
            hash=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
            fixed=select(lambda a,b:a["errors"] and not b["errors"]),
            protected=select(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
            new=select(lambda a,b:set(b["errors"])-set(a["errors"])),
            changed_contacts=select(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
            delta={k:round(sum(r["public"][k]-prior[i]["public"][k] for i,r in rows.items()),7)
                    for k in ("steps","models","cost")},
            residual={k:r["errors"] for k,r in rows.items() if r["errors"]},
            changes={k:r for k,r in rows.items() if prior[k]!=r})
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps({Path(p).stem:run(Path(p)) for p in sys.argv[1:]},indent=1))
