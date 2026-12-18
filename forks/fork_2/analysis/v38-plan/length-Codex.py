"""Cross the upstream display length and the downstream word-count restriction."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"challenge-Codex.py"))
F,L,E=(C[k] for k in ("F","L","E"))


def run(paths):
    levels=("muted lake blue sea green","soft muted lake blue sea green","pale soft muted lake blue sea green",
            "deep pale soft muted lake blue sea green","a b c d e f g h teal",
            "calm soft dusty pale antique olive green","silky soft dusty pale antique olive green")
    assert [len(x) for x in levels[-2:]]==[40,41]
    report={}
    for path in paths:
        agent=F["load"](str(path))
        series=report[path.stem]={}
        for color in levels:
            line="I like "+color+"."
            rows={}
            for name,end,want in (("normal","","buy"),("prepare"," I will pay myself.","prepare"),
                                  ("stop"," Leave my basket alone, I'll pay for it myself.","stop"),
                                  ("pay"," Please pay now.","buy")):
                c=dict(query=E["MAIN"],color=color,answer=line+end,want=want)
                rows[name]=L["public"](agent,name,c)["public"]
            series[color]=dict(length=len(color),words=len(color.split()),rows=rows,
                displayed=[any(color in q.lower() for q in r["messages"]) for r in rows.values()],
                errors={k:v["errors"] for k,v in rows.items() if v["errors"]})
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
