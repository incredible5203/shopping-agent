"""Run v30's protected paths and planned recovery oracles directly on the deployed file."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
BASE=FORK/"agent_v30.py"
DIST=FORK/"dist/agent.py"
load=lambda n:runpy.run_path(str(HERE.parent/(n+"-Codex.py")))
read=lambda n:json.loads((HERE.parent/(n+"-Codex.json")).read_bytes())
pins=read("v31-plan/sources")["trials"]


def normalized(data):
    return json.loads(json.dumps(data))


def compare(before,after,original):
    assert normalized(before)==normalized(after)==original
    packed=json.dumps(original,sort_keys=True).encode()
    return dict(cases=len(original),equal=True,sha256=sha256(packed).hexdigest())


def recovery():
    # The plan's main() asserts that the working file is still v30. Use its
    # original store and oracle directly with each immutable path instead.
    r=load("v31-plan/recovery-check")
    report=read("v31-plan/recovery-check")
    def test(path):
        agent=r["F"]["load"](str(path))
        return [r["fresh"](agent,row["case"],row["pick"],row["route"]) for row in report["rows"]]
    original=[row["outcomes"]["base"] for row in report["rows"]]
    assert all(row["outcomes"]["dpt"]=="=" for row in report["rows"])
    checked=compare(test(BASE),test(DIST),original)
    return dict(**checked,bought=sum(bool(r["paid"]) for r in original),
                unresolved=sum(bool(r["faults"]) for r in original))


def choices():
    o=load("v30-build/offer")
    original=read("v30-build/offer")
    oracle={k:original["legend"][v] for k,v in original["arms"]["ac"]["rows"].items()}
    def test(path):return o["panel"](o["F"]["load"](str(path)))
    checked=compare(test(BASE),test(DIST),oracle)
    assert all(row["correct"] for row in oracle.values())
    return dict(**checked,orders=sum(row["ending"]=="bought" for row in oracle.values()),
                charges=sum(row["cents"] for row in oracle.values()))


def authority():
    b=load("v30-plan/authority-boundary")
    source=read("v30-plan/authority-boundary")["arms"]["ac"]
    result={}
    old,new=[b["evaluate"](p.read_text()) for p in (BASE,DIST)]
    for k in ("rows","shared"):
        result[k]=compare(old[k],new[k],source[k])
        assert all(row["correct"] for row in new[k].values())
    control=read("v30-plan/authority-check")
    for k,fn in (("whole",b["M"]["loops"]),("fresh",b["M"]["replay"])):
        oracle={i:control["legend"][v] for i,v in control["arms"]["ac"][k]["rows"].items()}
        result[k]=dict(**compare(fn(BASE.read_text()),fn(DIST.read_text()),oracle),
                       passed=sum(row["correct"] for row in oracle.values()))
    return result


def main():
    old,new=sha256(BASE.read_bytes()).hexdigest(),sha256(DIST.read_bytes()).hexdigest()
    assert old==pins["base"]["sha256"] and new==pins["dpt"]["sha256"]
    assert DIST.read_bytes()==(FORK/"agent.py").read_bytes()
    return dict(control=old,installed=new,recovery=recovery(),choices=choices(),authority=authority())


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(),indent=1))
