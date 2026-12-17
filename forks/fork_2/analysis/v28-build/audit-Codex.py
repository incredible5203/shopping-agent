"""Verify the development bytes against every retained build result and report remaining defects."""
from hashlib import sha256
from pathlib import Path
import ast,json,re,runpy,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
def read(name):
    return json.loads((HERE/(name+"-Codex.json")).read_bytes())


def metrics(rows):
    def ok(row):
        return row.get("correct",not row.get("errors"))
    orders=[r for r in rows if r["state"]=="bought"]
    return dict(cases=len(rows),passed=sum(map(ok,rows)),purchases=len(orders),
                unauthorized=sum(not ok(r) for r in orders),
                validated_units=sum(sum((r.get("order") or r.get("receipt")).values()) for r in orders if ok(r)),
                valid_declines=sum(ok(r) and r["state"]=="declined" for r in rows),
                checkout_cents=sum(r.get("charged",r.get("charge")) for r in rows),
                contacts=sum(len(r["contacts"]) if isinstance(r["contacts"],list) else r["contacts"] for r in rows),
                edits=sum(r["edits"] for r in rows),steps=sum(r["steps"] for r in rows),
                local_model_attempts=sum(r["model_attempts"] for r in rows),
                agent_usd=sum(r["cost"] for r in rows),validator_usd=0)


def inspect(candidate):
    source,build,gates=map(read,("source","build","verification"))
    base=(FORK/"agent_v27.py").read_bytes()
    text=candidate.read_bytes()
    pin=sha256(text).hexdigest()
    assert sha256(base).hexdigest()==source["control"]["sha256"]==read("exposure")["source"]
    assert pin==build["artifact_sha256"]==source["trials"]["proposed"]["sha256"]==gates["sha256"]
    assert pin==read("preservation")["tested"]==read("timing")["sha256"]["proposed"]
    assert len(text)==build["artifact_bytes"]==gates["bytes"]<900000 and build["ok"]
    assert not re.search(rb"\btrain\b",text,re.I)
    assert gates["current_passed"]==49 and not gates["static_findings"]
    assert gates["duties"]==67 and gates["holds"]==56 and gates["pages"]==21
    assert gates["transport_equal"] and gates["resource_scenarios"]==9 and gates["independent_equal"]
    assert gates["historical"]==json.loads((HERE.parent/"v28-plan/gates-reserve-Codex.json").read_bytes())["historical"]
    recovery=gates["recovery"]
    assert recovery["orders"]==156 and recovery["cases"]==672
    assert not any(recovery[k] for k in ("invalid_or_unfinished","lost_orders","switched_orders","changed_call_traces","new_orders"))
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert [team[0],team[-1]]==gates["team"] and team[-1]=="worst 0"
    assert team[0].startswith("artifact "+pin+" ") and team[0].endswith("353 353")
    module=runpy.run_path(str(HERE/"independent-Codex.py"))["F"]["load"]
    def prompts(p):
        return {k:v for k,v in vars(module(str(p))[0]).items() if k.isupper() and isinstance(v,str)}
    before=prompts(FORK/"agent_v27.py")
    after=prompts(candidate)
    assert set(before)-set(after)=={"NOTATION","NOTATION_EDGE"} and all(before[k]==v for k,v in after.items())
    history=read("replay")
    assert history["trials"]["proposed"]==pin
    totals={}
    for version,v in history["results"].items():
        t=v["totals"]
        assert t["control"]==t["proposed"]==t["raw"]==t["short"]
        assert not t["proposed"]["changed"]
        for k in ("cases","complete","wins","repeated_wins","orders","declines","credited_positions"):
            totals[k]=totals.get(k,0)+t["proposed"][k]
    assert (totals["cases"],totals["complete"],totals["wins"])==(296,288,201)
    groups={}
    for name in ("independent","revision"):
        d=read(name+"-build")
        for a in d["arms"]:
            if a["name"] not in ("agent_v27.py","proposed.py"):
                continue
            arm="control" if a["name"]=="agent_v27.py" else "proposed"
            assert a["sha256"]==(pin if arm=="proposed" else source["control"]["sha256"])
            buckets={}
            for key,idx in a["results"].items():
                kind=d["cases"][key.split("/")[0]]["group"]
                buckets.setdefault(kind,[]).append(d["traces"][idx])
            result={label:metrics(rows) for label,rows in buckets.items()}
            result["primary"]=metrics([row for label,rows in buckets.items() if label!="supplement" for row in rows])
            groups.setdefault(name,{})[arm]=result
    for name in ("safety","conversation","dispatch"):
        assert read(name)["results"]["proposed"]["sha256"]==pin
    core=read("safety")["results"]
    unresolved={k:v["unauthorized"] for k,v in core["proposed"]["groups"].items()}
    assert unresolved["original"]+unresolved["fresh"]==24
    assert not read("dispatch")["results"]["proposed"]["failures"]
    assert not read("conversation")["results"]["proposed"]["lost"]
    for script in HERE.glob("*.py"):
        ast.parse(script.read_text(),filename=str(script))
    return dict(sha256=pin,source_bytes=len(text),retained_string_constants=len(after),history=totals,
                local_groups=groups,remaining_unauthorized_by_prior_group=unresolved,
                authority_release_gate_passed=not any(unresolved.values()),
                interpretation="Local tests overlap. Validated units count units on correct purchases. Recorded credits are available only for completed archive histories.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    path=Path(sys.argv[1]) if len(sys.argv)>1 else FORK/"agent.py"
    if len(sys.argv)==1:
        assert path.read_bytes()==(FORK/"dist/agent.py").read_bytes()
    print(json.dumps(inspect(path),indent=2))
