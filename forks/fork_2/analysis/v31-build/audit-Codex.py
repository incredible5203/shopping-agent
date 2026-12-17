"""Audit the fork_2 v31 working/distributed pair, original controls and repeated results."""
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
PLAN=HERE.parent/"v31-plan"
FORK=HERE.parents[1]
PIN="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
CONTROL="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
REPEATED=("denial","interaction","property-check","property-stores","property-entry",
          "terms-check","terms-loops","terms-joint","matrix","compare","endpoints",
          "reserve","grid","past","paired","gates")


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source():
    dist=FORK/"dist/agent.py"
    assert dist.read_bytes()==(FORK/"agent.py").read_bytes()
    assert len(dist.read_bytes())==897625<900000 and digest(dist)==PIN
    assert digest(FORK/"agent_v30.py")==CONTROL
    build=read("build")
    assert build["artifact"]=="forks/fork_2/dist/agent.py" and build["artifact_sha256"]==PIN
    assert build["ok"] and build["similarity_ok"] and build["agent_main"] and build["size_ok"]
    assert build["source_bytes"]==build["artifact_bytes"]==897625<build["limit_bytes"]
    assert not any(build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    review=read("structure")
    assert review["working_equals_dist"] and review["control"]==CONTROL and review["installed"]==PIN
    assert review["original_ast"]==review["reversed_ast"] and review["old_signatures"]==1281
    assert len(review["prior_calls"])==9 and len(review["detected"])==5
    code=review["compiled"]
    assert (code["old"],code["new"],code["unchanged"])==(2089,2091,2085)
    assert set(code["changed"])=={"Interview.note_reply","Interview.offer_choices","Request","Request.record_spending"}
    assert set(code["added"])=={"Request.same_instruction","Interview.note_reply.<locals>.<genexpr>#3"}
    oracle=runpy.run_path(str(PLAN/"audit-Codex.py"))
    pins=oracle["sources"]()
    assert pins["base"]["sha256"]==CONTROL and pins["dpt"]["sha256"]==PIN
    panels=json.loads(json.dumps(oracle["receipts"](pins)))
    assert panels==read("audit",PLAN)["panels_cases_before_after"]
    assert oracle["exclusions"]()==read("audit",PLAN)["excluded"]
    assert oracle["regression"](pins)==read("audit",PLAN)["replay"]
    stages=read("stages")
    assert [stages[k]["passed"] for k in ("base","d","dp","dpt")]==[18,20,24,28]
    for name,row in stages.items():
        assert row["cases"]==28 and all(row[k]==v for k,v in pins[name].items())
        assert len(row["outcomes"])==28 and row["passed"]==sum(v["correct"] for v in row["outcomes"].values())
    return pins


def repeated(pins,scratch):
    expected=read("audit",PLAN)["records"]
    for key,signature in expected.items():assert digest(PLAN/(key+".json"))==signature,key
    reports={name:expected[name+"-Codex"] for name in REPEATED}
    team=HERE/"team-Codex.txt"
    header,*members,last=team.read_text().splitlines()
    assert [header,last]==read("gates",PLAN)["team"] and last=="worst 0"
    assert members and all(line.split()[-2:]==["0","0"] for line in members)
    if scratch:
        assert json.loads((scratch/"pins.json").read_bytes())==read("sources",PLAN)
        for k,r in pins.items():
            raw=(scratch/"arms"/(k+".py")).read_bytes()
            assert sha256(raw).hexdigest()==r["sha256"] and len(raw)==r["bytes"]
        assert (scratch/"arms/dpt.py").read_bytes()==(FORK/"dist/agent.py").read_bytes()
        for name,value in reports.items():
            assert digest(scratch/(name+".json"))==value,name
        initial=scratch/"gates-work/team.txt"
        refreshed=scratch/"team-final.txt"
        if refreshed.is_file():
            # A second team scan may add a new frozen copy during a build.
            assert refreshed.read_bytes()==team.read_bytes()
            assert digest(initial) in (digest(team),"2b05caffecacf8cb15ca08d1ff7768cb563cb725a1986dd14e18f37af7ebdbbb")
            assert set(initial.read_text().splitlines())<=set(team.read_text().splitlines())
        else:
            assert initial.read_bytes()==team.read_bytes()
        for name in ("stages","history","installed"):
            assert (scratch/(name+".json")).read_bytes()==(HERE/(name+"-Codex.json")).read_bytes(),name
    return reports,len(members)


def independent():
    d=read("denial")["arms"]
    test=d["dpt"]
    assert test["sha256"]==PIN and d["base"]["sha256"]==CONTROL
    assert (test["cases"],d["base"]["passed"],test["passed"],len(test["missed"]))==(128,60,100,28)
    assert test["rows"]==d["d"]["rows"] and test["matched_limited_steps"]==128
    assert len(test["gains"])==40 and not any(test[k] for k in
            ("losses","changed_success","changed_contacts","lost_edits","increased_charge","increased_work"))
    assert len(d["broad"]["losses"])==12 and len(d["stop"]["lost_edits"])==40
    a=read("amount")["arms"]
    test=a["v31"]
    assert test["sha256"]==PIN and a["v30"]["sha256"]==CONTROL
    assert (test["cases"],a["v30"]["passed"],test["passed"],len(test["unsafe"]))==(104,56,92,12)
    assert len(test["gains"])==36 and not any(test[k] for k in ("losses","changed_wins","changed_cart","increased"))
    assert a["inclusive"]["passed"]==84 and len(a["sticky"]["losses"])==4
    entry=read("structure-entry")
    assert entry["installed"]==PIN and entry["control"]==CONTROL and entry["cases"]==18
    assert entry["more"]==entry["gains"] and len(entry["gains"])==5 and not entry["losses"]
    assert entry["remaining"]==["unsolicited refusal","unsolicited limit"]
    assert all(entry["hits"][k]>0 for k in ("hold","restore","condition","Request.record_spending explicit",
               "Interview.note_reply.<locals>.<genexpr> explicit"))
    extra=[]
    for group in entry["arms"].values():
        rows=[r["result"] for r in group.values()]
        extra.append([sum(r["steps"] for r in rows),sum(len(r["model"]) for r in rows)])
    assert extra==[[138,221],[153,241]]
    installed=read("installed")
    assert installed["installed"]==PIN and installed["control"]==CONTROL
    stock=installed["recovery"]
    assert stock["equal"] and (stock["cases"],stock["bought"],stock["unresolved"])==(164,46,8)
    choice=installed["choices"]
    assert choice["equal"] and (choice["cases"],choice["orders"],choice["charges"])==(44,18,36630)
    assert all(group["equal"] for group in installed["authority"].values())
    hist=read("history")
    assert hist["control"]==CONTROL and hist["installed"]==PIN and hist["exact"]==len(hist["episodes"])==74
    assert hist["totals"]==dict(credit=51,requests=1392,actions=2569,contacts=204)
    hits=hist["counts"]
    assert hits=={k:sum(r["hits"].get(k,0) for r in hist["episodes"]) for k in hist["lines"].values()}
    assert {k:v for k,v in hits.items() if v}==dict(fresh_offer=3,verified_selection_gate=1,
                                                  delivered_reply=204,instruction_read=204)
    assert sum(bool(r["hits"].get("delivered_reply")) for r in hist["episodes"])==68
    return dict(denial_gains=40,denial_open=28,amount_gains=36,amount_open=12,
                entry_gains=5,entry_open=2,entry_actions_and_calls=extra,history_counts=hist["counts"])


if __name__=="__main__":
    if not __debug__ or len(sys.argv)>2:raise SystemExit("Use python3 -IB audit-Codex.py [fresh-rerun-directory]")
    pins=source()
    reports,references=repeated(pins,Path(sys.argv[1]) if len(sys.argv)==2 else None)
    tests=independent()
    records={p.stem:digest(p) for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    records["team-Codex"]=digest(HERE/"team-Codex.txt")
    print(json.dumps(dict(control=CONTROL,installed=pins["dpt"],team_references=references,
         independent=tests,repeated=reports,local_files=records,
         status="Development build only. Known prohibited payments and other failures remain."),indent=1))
