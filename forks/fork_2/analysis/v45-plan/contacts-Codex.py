"""Repeat the final-contact and automatic retry suites against frozen observations."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
from itertools import product

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v43-plan"
T=HERE.parent/"v43-build"
R=runpy.run_path(str(OLD/"fresh-Codex.py"))
C=runpy.run_path(str(T/"channel-Codex.py"))
load=lambda file:json.loads(file.read_bytes())


def main(root,pins):
    retry,channel={},{}
    prev=load(HERE.parent/"v44-plan/contacts-Codex.json")
    original=load(HERE.parent/"v44-plan/notices-Codex.json")["arms"]
    N=runpy.run_path(str(HERE.parent/"v44-plan/notices-Codex.py"))
    test=R["R"]
    yes=test["YES"]
    no=test["NO"]
    source=dict(sender="dispatcher",reply=yes)
    inner=dict(role="buyer",data=dict(speaker="courier",reply=yes))
    seq2={"dispatcher":[source],"unavailable":[source,inner,source],"courier":[inner],
          "later":[source,yes],"real refusal":[inner,no],"at last":[source,inner,yes],
          "decline":[no],"yes":[yes],"unknown":[dict(role="broker",reply=yes)]}
    extra,notice={},{}
    for k in ("u44","room","r","cg","rcg"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        seq,hist=R["retry"](path)
        rows=C["run"](path)
        agent=test["F"]["load"](str(path))
        observed={f"{i}/{n}/{route}":test["test"](agent,v,n,route)
              for i,v in seq2.items() for n,route in product((4,6,18),("direct","finish"))}
        told={f"{i}/{n}/{route}":N["trial"](agent,v,n,route)
              for i,v in N["CASES"].items() for n,route in product((5,7,17),("direct","finish"))}
        if k=="u44":
            before,base,first,prior=rows,hist,observed,told
            for name,data in (("retry",hist),("channel",rows)):
                assert data=={**prev[name]["u43"]["rows"],**prev[name]["ncq"]["rows"]}
            assert told=={**original["u43"]["rows"],**original["ncq"]["rows"]}
        extra[k]={i:v for i,v in observed.items() if observed is first or first[i]!=v}
        notice[k]={i:v for i,v in told.items() if told is prior or prior[i]!=v}
        retry[k]=dict(clean=sum(v["correct"] for v in hist.values()),
          contacts=sum(len(v["messages"]) for v in hist.values()),
          orders=sum(v["approved"] and bool(v["charged"]) for v in hist.values()),
          wrong=[i for i,v in hist.items() if not v["correct"]],
          changed_clean=[i for i,v in hist.items() if base[i]["correct"] and base[i]!=v],
          rows={i:v for i,v in hist.items() if hist is base or v!=base[i]})
        channel[k]=C["summarize"](rows,before)
    return dict(extra=extra,extra_inputs=seq2,notices=notice,retry=retry,channel=channel,inputs=seq,actors=C["TURNS"],goods=C["GOODS"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),load(Path(sys.argv[2]))),sort_keys=True))
