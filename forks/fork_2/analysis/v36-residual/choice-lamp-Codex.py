"""Replay a lamp holdout created after the candidate definitions against the frozen build."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
LOAD=lambda x:runpy.run_path(str(x))
A=LOAD(HERE/"choice-Codex.py")
B=HERE.parent/"v36-build"
L=LOAD(B/"choice-Codex.py")
FROZEN=HERE.parents[1]/"agent_v36.py"
HOLDOUT=json.loads((B/"choice-Codex.json").read_bytes())


def execute(path):
    agent=L["F"]["load"](str(path))
    cases=L["plans"]()
    assert cases==HOLDOUT["plans"]
    rows={key+"/"+route:L["play"](agent,spec,route) for key,spec in cases.items()
          for route in ("direct","finish")}
    return json.loads(json.dumps(rows))


def compare(extra=None):
    text=FROZEN.read_text()
    assert text==A["control"]()
    refs={**HOLDOUT["arms"]["v35"]["rows"],**HOLDOUT["arms"]["v36"]["rows"]}
    prior={k:HOLDOUT["records"][h] for k,h in refs.items()}
    result={}
    with TemporaryDirectory() as work:
        sources=A["variants"](text)
        if extra:sources["external"]=extra.read_text()
        for tag,source in sources.items():
            path=Path(work)/(tag+".py")
            path.write_text(source)
            assert len(source.encode())<900000
            tests=execute(path)
            if tag=="qrsec":assert tests==prior
            def cases(test):
                return [k for k,r in tests.items() if test(prior[k],r)]
            result[tag]=dict(bytes=len(source.encode()),sha256=sha256(source.encode()).hexdigest(),
                cases=len(tests),clean=sum(not r["failures"] for r in tests.values()),
                protected=cases(lambda a,b:not a["failures"] and a["public"]!=b["public"]),
                added=cases(lambda a,b:set(b["failures"])-set(a["failures"])),
                gained=cases(lambda a,b:a["failures"] and not b["failures"]),
                prohibited=cases(lambda a,b:"forbidden checkout" in b["failures"]),
                edits=cases(lambda a,b:"forbidden edit" in b["failures"]),
                differences=cases(lambda a,b:a!=b),
                calls=sum(r["public"]["steps"] for r in tests.values()),
                contacts=sum(len(r["public"]["messages"]) for r in tests.values()),
                observations=sha256(json.dumps(tests,sort_keys=True).encode()).hexdigest())
            if tag!="labels":
                assert not result[tag]["protected"] and not result[tag]["added"]
                if tag!="external":assert tests==prior
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=1))
