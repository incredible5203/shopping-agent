"""Audit the installed or frozen v36 bytes, repeated reports and independent public traces."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse, json, runpy, subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v36-plan"
PIN="7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
BEFORE="23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
REPORTS="""baseline sources authority stock gates matrix paired joint interaction grid past preserve
reserve endpoints entry-joint entry-challenge relay-joint restart-joint ledger seller-history sequence
choice-joint stock-check stock-joint-legacy structure audit""".split()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
digest=lambda raw:sha256(raw).hexdigest()


def installed(frozen,working):
    gen=runpy.run_path(str(PLAN/"sources-Codex.py"))
    original=gen["B"]["control"]()
    assert digest(original.encode())==BEFORE
    proposed=gen["apply"](gen["B"]["compact"](original),"qrsec").encode()
    assert len(proposed)==899916 and digest(proposed)==PIN
    if working or not frozen:
        assert proposed==(FORK/"agent.py").read_bytes()==(FORK/"dist/agent.py").read_bytes()
    if frozen:
        version=json.loads((FORK/"agent_v36.json").read_bytes())
        assert (FORK/"agent_v36.py").read_bytes()==proposed
        assert version["version"]==36 and version["source"]["same_bytes_as_artifact"]
        assert version["source"]["sha256"]==PIN
        assert version["artifact"]==dict(bytes=899916,sha256=PIN)
        assert version["gates"]["ok"] and not version["submissions"] and not version["paid_evaluations"]
        assert version["gates"]["report"]=="forks/fork_2/dist/gate-v36.json"
        gate=json.loads((FORK/"dist/gate-v36.json").read_bytes())
        assert gate["ok"] and gate["artifact_bytes"]==899916 and gate["artifact_sha256"]==PIN
        for path in ("agent.py","dist/agent.py"):
            ref=version["build_commit"]+":forks/fork_2/"+path
            assert proposed==subprocess.check_output(["git","show",ref],cwd=HERE)
    build=read("build")
    assert build["artifact_sha256"]==PIN and build["artifact_bytes"]==build["source_bytes"]==len(proposed)
    assert build["ok"] and build["agent_main"] and build["similarity_ok"] and build["size_ok"]
    assert build["artifact"]=="forks/fork_2/dist/agent.py"
    assert not any(build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    return read("sources",PLAN)["trials"]["qrsec"]


def repeated(work):
    out={}
    for name in REPORTS:
        ref=(PLAN/(name+"-Codex.json")).read_bytes()
        if work is not None:
            assert ref==(work/(name+".json")).read_bytes(),name
        out[name]=digest(ref)
    assert read("audit",PLAN)["proposed"]["sha256"]==PIN
    assert read("audit",PLAN)["release"] is False
    return out


def compare(before,after,field):
    assert before.keys()==after.keys()
    for k,b in after.items():
        a=before[k]
        assert set(b[field])<=set(a[field]),k
        if not a[field]:assert a["public"]==b["public"],k
    def counts(rows):
        return dict(clean=sum(not r[field] for r in rows.values()),
                    errors=dict(sorted(Counter(f for r in rows.values() for f in r[field]).items())))
    return dict(cases=len(after),v35=counts(before),v36=counts(after))


def shops():
    choice,stock=read("choice"),read("stock")
    assert choice["arms"]["v36"]["sha256"]==stock["candidate"]==PIN
    assert choice["arms"]["v35"]["sha256"]==stock["control"]==BEFORE
    old=choice["arms"]["v35"]["rows"]
    new={**old,**choice["arms"]["v36"]["rows"]}
    rebuild=lambda refs:{k:choice["records"][h] for k,h in refs.items()}
    lamp=compare(rebuild(old),rebuild(new),"failures")
    scoop=compare(stock["rows"],{**stock["rows"],**stock["changes"]},"faults")
    assert (lamp["cases"],lamp["v35"]["clean"],lamp["v36"]["clean"])==(238,154,210)
    assert (scoop["cases"],scoop["v35"]["clean"],scoop["v36"]["clean"])==(232,140,212)
    assert not any(stock["v36"][k] for k in ("more_actions","changed_contacts","changed_clean","new_faults"))
    assert not any(choice["arms"]["v36"][k] for k in ("added","changed_clean","more","changed_questions"))
    extra=read("relay")
    assert extra["arms"]["v36"]["sha256"]==PIN and extra["arms"]["v35"]["sha256"]==BEFORE
    result=dict(lamp=lamp,scoop=scoop)
    for label,counts in (("relay",(156,128,144)),("pending",(13,6,11))):
        trial=extra["arms"]["v36"]["panels"][label]
        start=extra["arms"]["v35"]["panels"][label]["records"]
        rows=lambda refs:{k:extra["records"][h] for k,h in refs.items()}
        data=compare(rows(start),rows({**start,**trial["records"]}),"errors")
        assert (data["cases"],data["v35"]["clean"],data["v36"]["clean"])==counts
        assert not trial["changed_contacts"] and set(trial["increased"])<=set(trial["fixed"])
        result[label]=data
    return result


def main(args):
    return dict(control=BEFORE,installed=installed(args.frozen,args.working),repeated=repeated(args.work),
                shops=shops(),release=False)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path,nargs="?")
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--working",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    print(json.dumps(main(args),indent=1))
    if args.release:raise SystemExit("Release blocked by prohibited payments and cart writes")
