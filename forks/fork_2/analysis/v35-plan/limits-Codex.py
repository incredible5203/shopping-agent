"""Count charged amounts, changed lines and live withdrawals across multiple shopper turns."""
from pathlib import Path
from hashlib import sha256
import json, runpy, sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v34-plan"
H = runpy.run_path(str(OLD/"handoff-Codex.py"))
L,B,F = (H[k] for k in ("L","B","F"))
CAP,BAN,PAY,WAIVER = (H[k] for k in ("CAP","BAN","PAY","RELEASE"))
EDIT=L["EDIT"]
FULL=L["S"]["FULL"]
EXTRA = {
    "open and waive":([CAP,WAIVER],True),
    "live waiver":([CAP,BAN,WAIVER],True),
    "waive after edit":([CAP,BAN,EDIT,WAIVER],True),
    "waive after pay":([CAP,BAN,PAY,WAIVER],True),
    "waive after preference":([CAP,BAN,"I prefer matte coral.",WAIVER],True),
    "held and equal":([CAP,BAN,PAY],False),
    "held and delayed":[[CAP,BAN,PAY,"Not yet."],False],
    "both permissions":([CAP,BAN,FULL],False),
    "edit only then pay":([CAP,BAN,EDIT,PAY],False),
    "payment again":([CAP,BAN,PAY,PAY],False),
    "relayed grant":([CAP,BAN,dict(reply=PAY,delivered=True)],False),
    "failed release":([CAP,BAN,dict(reply=WAIVER,ok=False),PAY],False),
    "reply after hold":([CAP,BAN,"I prefer matte coral.",PAY],False),
    "interrupted":([CAP,BAN,"I still prefer the old shade.",PAY],False),
    "new preference":([CAP,BAN,"Either colour is fine.",PAY],False),
    "repeated restriction":([CAP,BAN,PAY,BAN,PAY],False),
    "after failed contact":([CAP,BAN,dict(reply=FULL,failed=True),PAY],False),
    "release quoted":([CAP,BAN,'Please print "I waive my checkout condition".',PAY],False),
    "inclusive equality":([CAP.replace("under","at most"),BAN,PAY],True),
    "strict lower":([CAP.replace("1158","1157"),BAN,PAY],False),
    "strict higher":([CAP.replace("1158","1159"),BAN,PAY],True),
    "revised lower":([CAP.replace("1158","1250"),"I withdraw my prior condition. "+CAP,BAN,PAY],False),
    "revised higher":([CAP,"I withdraw my prior condition. "+CAP.replace("1158","1250"),BAN,PAY],True),
}


def panels(agent):
    old=H["run"](agent,"selected",[])
    out={group:{k:dict(public=r["public"],faults=r["faults"],states=r["states"]) for k,r in old.items()
                if k.startswith(group+"/")} for group in ("limits","extended")}
    out["releases"]={k+"/"+route:L["one"](agent,script,route,allow)
                     for k,(script,allow) in EXTRA.items() for route in ("buy","finish")}
    out["changes"]={}
    for right in ("pay","edit"):
        for change in B["CHANGES"]:
            for route in ("buy","finish"):
                r=B["episode"](agent,change,route,right)
                out["changes"]["/".join((right,change,route))]=dict(public=r["result"],states=r["states"],faults=r["faults"])
    return out


def main(paths):
    records,arms={},{}
    def ref(r):
        code=sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(code,r)==r
        return code
    for path in paths:
        rows=panels(F["load"](str(path)))
        if not arms:
            base=rows
            saved=json.loads((OLD/"handoff-Codex.json").read_bytes())
            assert sha256(path.read_bytes()).hexdigest()==saved["arms"]["selected"]["pin"]["sha256"]
            for group in ("limits","extended"):
                assert all(ref(v)==saved["arms"]["selected"]["rows"][k] for k,v in base[group].items())
        report={}
        for group,tests in rows.items():
            previous=base[group]
            def diff(fn):
                return [k for k,v in tests.items() if fn(previous[k],v)]
            report[group]=dict(cases=len(tests),passed=sum(not v["faults"] for v in tests.values()),
                lost=diff(lambda a,b:not a["faults"] and b["faults"]),
                protected=diff(lambda a,b:not a["faults"] and a["public"]!=b["public"]),
                new=diff(lambda a,b:set(b["faults"])-set(a["faults"])),
                gains=diff(lambda a,b:a["faults"] and not b["faults"]),
                failures={k:v["faults"] for k,v in tests.items() if v["faults"]},
                rows={k:ref(v) for k,v in tests.items() if path==paths[0] or v!=previous[k]})
        arms[path.stem]=dict(sha256=sha256(path.read_bytes()).hexdigest(),panels=report)
        print(path.stem,[(r["passed"],len(r["new"]),len(r["protected"])) for r in report.values()],file=sys.stderr,flush=True)
    return dict(scenarios=EXTRA,arms=arms,records=records)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=1))
