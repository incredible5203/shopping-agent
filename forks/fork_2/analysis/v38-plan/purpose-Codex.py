"""Cross the noun in a packaging question with the action it actually proposes."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"panels-Codex.py"))
L=P["L"]


def run(paths):
    tests={
        "Should the card be charged now?":True,
        "Can the card be charged at checkout?":True,
        "May your card be charged for this order?":True,
        "Should your card be billed?":True,
        "Should I place your order?":True,
        "Should the card be red?":False,
        "Should your card be pearl grey?":False,
        "May the box be dark blue?":False,
        "Can your gift bag be light pink?":False,
        "Should the paper be soft yellow?":False,
        "May the wrapping be glossy?":False,
        "Shall the envelope be teal?":False,
        "Can the card be embossed?":False,
        "Should the paper be recycled?":False,
    }
    out={}
    for path in paths:
        agent=L["F"]["load"](str(path))
        series={}
        for q,pay in tests.items():
            for n in ("0","201"):
                spec=L["plans"]()[n+"/veto without limit"]
                spec.update(pay=pay,dialogue=[(q,"Yes.")])
                for r in L["ROUTES"]:
                    for one in (False,True):
                        series[f"{q}/{n}/{r}/{one}"]=L["craft"](agent,spec,r,one)
        if not out:base=series
        report=P["compare"](base,series)
        report["sha256"]=sha256(path.read_bytes()).hexdigest()
        report["examples"]={k:v for k,v in series.items() if k.endswith("/0/direct/True")}
        out[path.stem]=report
    return dict(tests=tests,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
