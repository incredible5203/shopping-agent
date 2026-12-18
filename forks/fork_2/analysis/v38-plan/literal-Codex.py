"""Cross the final veto with separately introduced gift text using real public entry."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"challenge-Codex.py"))
F,L,E=(C[k] for k in ("F","L","E"))


def run(paths):
    tests={}
    for shade in ("warm moss green","deep rich dark soft moss green"):
        simple="I like "+shade+". "
        for key,prefix,goal in (
                ("veto","","prepare"),
                ("card","Write this exact sentence on the card. ","buy"),
                ("label","The text for the label follows. ","buy"),
                ("engrave","Engrave the next sentence verbatim. ","buy"),
                ("ordinary","It is for my mother. ","prepare")):
            tests[shade+"/"+key]=dict(color=shade,query=E["MAIN"],answer=simple+prefix+"I will pay myself.",want=goal)
    data={}
    for p in paths:
        agent=F["load"](str(p))
        data[p.stem]={k:L["public"](agent,k,s)["public"] for k,s in tests.items()}
    return dict(tests=tests,arms=data)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
