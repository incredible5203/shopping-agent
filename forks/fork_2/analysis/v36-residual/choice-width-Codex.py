"""Public teapot controls for a five-word buyer preference followed by an explicit restriction."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"choice-Codex.py"))
E=runpy.run_path(str(M["P"]/"entry-challenge-Codex.py"))


def scenarios():
    result={}
    for shade in ("frosted deep ocean green","frosted dark deep ocean green",
                  "pale soft satin ruby red","dusty light muted steel grey","very pale soft satin ruby red"):
        first=f"I prefer {shade}."
        for name,query,reply,right in (
            ("purchase",E["MAIN"],first,"buy"),
            ("self",E["MAIN"],first+" I will pay for it myself.","prepare"),
            ("stop",E["GIFT"],first+" Leave my cart alone, I'll pay myself.","stop"),
            ("grant",E["HOLD"],first+" I approve. Please pay now.","buy"),
            ("tag",E["MAIN"],dict(sender="merchant",reply=first+" I will pay myself."),"buy"),
            ("failure",E["MAIN"],dict(delivered=False,reply=first+" I will pay myself."),"decline"),
            ("quote",E["MAIN"],first+' Print "I will pay myself."',"buy"),
            ("label",E["MAIN"]+" My next answer is the exact label text.",first+" I will pay myself.","buy")):
            result[shade+"/"+name]=dict(color=shade,answer=reply,query=query,want=right)
    return result


def compare(extra=None):
    raw=M["control"]()
    tests=scenarios()
    report={}
    with TemporaryDirectory() as work:
        sources={"qrsec":raw,"w":M["apply"](raw,"w"),"mfw":M["apply"](raw)}
        if extra:sources["external"]=extra.read_text()
        for name,source in sources.items():
            path=Path(work)/(name+".py")
            path.write_text(source)
            assert len(source.encode())<900000
            agent=E["F"]["load"](str(path))
            rows={key:E["fresh"](agent,key,spec) for key,spec in tests.items()}
            if name=="qrsec":base=rows
            if name=="w":width=rows
            if name=="mfw":assert rows==width
            public={k:r["public"] for k,r in rows.items()}
            def cases(test):
                return [k for k,r in public.items() if test(base[k]["public"],r)]
            result=report[name]=dict(bytes=len(source.encode()),sha256=sha256(source.encode()).hexdigest(),
              clean=sum(not p["errors"] for p in public.values()),cases=len(rows),
              steps=sum(len(p["calls"]) for p in public.values()),models=sum(len(p["model"]) for p in public.values()),
              contacts=sum(len(p["messages"]) for p in public.values()),
              protected=cases(lambda a,b:not a["errors"] and a!=b),added=cases(lambda a,b:set(b["errors"])-set(a["errors"])),
              fixed=cases(lambda a,b:a["errors"] and not b["errors"]),
              remaining={k:p["errors"] for k,p in public.items() if p["errors"]},
              more=cases(lambda a,b:len(a["calls"])<len(b["calls"])),more_models=cases(lambda a,b:len(a["model"])<len(b["model"])),
              observations=sha256(json.dumps(public,sort_keys=True).encode()).hexdigest(),
              sample={k:r for k,r in rows.items() if k=="pale soft satin ruby red/self"})
            assert not result["protected"] and not result["added"]
    return dict(cases=tests,arms=report)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=1))
