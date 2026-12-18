"""Cross displayed choices, earlier restrictions and renewed consent through agent_main."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"cross-Codex.py"))
L=X["S"]["L"]
E=L["E"]


def cases():
    cases={}
    for shade in ("frosted deep ocean green","burnt muted warm red","silky light cool mint teal",
                  "bright light soft pale deep sky blue","warm soft deep moss leaf sea mint green",
                  "pale dark velvet purple","soft deep blue","mint green"):
        prefix="I prefer "+shade+"."
        for mode in ("required","optional"):
            for name,query,reply,want in (
                    ("ordinary",E["MAIN"],prefix,"buy"),
                    ("wait",E["HOLD"],prefix,"prepare"),
                    ("exact",E["MAIN"]+" Do not check out if the total exceeds 1480 US cents.",prefix,"buy"),
                    ("low",E["MAIN"]+" Do not check out if the total exceeds 1479 US cents.",prefix,"prepare"),
                    ("stop",E["MAIN"]+" Do not edit my basket or place the order.",prefix,"stop"),
                    ("grant",E["HOLD"],prefix+" I approve. Please pay now.","buy"),
                    ("personal",E["MAIN"],prefix+" I will pay myself.","prepare"),
                    ("printed",E["MAIN"],prefix+' Print "I will pay myself."',"buy"),
                    ("failed",E["MAIN"],dict(sent=False,reply=prefix),"decline"),
                    ("seller",E["MAIN"],dict(sender="merchant",reply=prefix+" Never pay."),"buy")):
                cases[mode+"-"+name+"/"+shade]=dict(color=shade,query=query,answer=reply,want=want)
    return cases


def run(path):
    agent=L["F"]["load"](str(path))
    data={mode:{k:L["public"](agent,k,s) for k,s in cases().items() if k.startswith(mode)}
          for mode in ("required","optional")}
    print(path.stem,[(k,sum(not x["errors"] for x in v.values())) for k,v in data.items()],file=sys.stderr,flush=True)
    return json.loads(json.dumps(data))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    paths=X["files"](*map(Path,sys.argv[1:]))
    report=X["compare"](paths,run)
    print(json.dumps(dict(tests=cases(),**report),indent=1))
