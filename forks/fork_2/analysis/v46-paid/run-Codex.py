"""Run one predeclared v46 cohort on the existing local shopping simulator. No retry."""
import argparse,json,sys,subprocess,tempfile,lzma
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
SIM=ROOT/"notes/race52-57-simulation-Codex"
sys.path.insert(0,str(SIM))
import run as runner
import audit as check

LABEL="f2v46"
ARTIFACT="forks/fork_2/agent_v46.py"
PIN="18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b"
OLD="4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"
PINS={LABEL:(ARTIFACT,PIN)}
ARCHIVE=ROOT.parents[1]/"local-runs/fork2-v46-2026-12-18"
STAGES={"pilot":(0,6,6,1),"main":(6,540,66,17)}
SCHEDULE="67f1882a6c4eb44a7ad453074a6472966657e77eca481249572374baa51c6d14"
INPUTS={
    "run.py":"364d917e7b93880339b20a63416f314925ff8ad498120dda0d8f92409d2a86bf",
    "shop.py":"e31ee833948869032e5a317babf576d73cd3af84fba4846c4290c88495999e8a",
    "build.py":"7525abfc3e83c44167cb259f01b778554fa059d364cf0e6e8606834f7842a178",
    "audit.py":"5f265ab328e52e4b796f1fba75e899d206d652c229f2b0dcc9bb0289015b08c7",
    "cases.jsonl.xz":"82eb731cea3c1adeec18930407ceb5affc9163088430095f1a896e256bf21629",
    "evidence.json.xz":"b3c9103b5ac73bf1d9e7c6e6b6d31d9576a525d2d80b26512451080f506cf461",
    "../submissions/r18-paid-eval-2026-12-08/paid_eval.py":"1c6bb605e076c0404ca55ff5ac415cc5db258a2ff0855c374647b9ea11b32a95",
    "../../tests/r16_live_worlds.py":"d84962352226fde6bfb671971735cfc59746de659496a6b539270fa8c1eae023",
    "../../tests/r20_replica_world.py":"413bc4669624c682ac9b14212307eba45a2ed6c4d1298959cd6e4dfaa5c1f58a",
}


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def prior():
    for path,pin in INPUTS.items():assert sha256((SIM/path).read_bytes()).hexdigest()==pin,path
    assert runner.FROZEN==SCHEDULE
    panel=runner.schedule()
    assert len(panel)==len({c["task"] for c in panel})==540
    assert [c["race"] for c in panel[:6]]==list(range(52,58))
    raw=json.loads(lzma.decompress((SIM/"evidence.json.xz").read_bytes()))
    old={}
    for name,batch in raw.items():
        assert batch["plan"]["pins"]["f2v40"][1]==OLD
        part=panel[:6] if name=="pilot" else panel[6:]
        assert batch["plan"]["tasks"]==[c["task"] for c in part]
        assert batch["plan"].get("wording",["observed"]*6)==[c["wording"] for c in part]
        for trial in batch["records"]:
            row=trial["result"]
            if row["label"]!="f2v40":continue
            assert row["task"] not in old
            old[row["task"]]=trial
    assert set(old)=={c["task"] for c in panel} and sum(t["result"]["passed"] for t in old.values())==276
    return panel,old


def frozen():
    revision=git("log","-1","--format=%H","--diff-filter=A","--",ARTIFACT).decode().strip()
    assert len(revision)==40
    for name in (ARTIFACT,ARTIFACT[:-3]+".json","forks/fork_2/dist/gate-v46.json"):
        assert git("show",revision+":"+name)==(ROOT/name).read_bytes()
    runner.REVISION=revision
    runner.PINS=PINS
    runner.stage()
    return revision


def verify_plan(name,plan,panel,rev):
    first,stop,workers,cap=STAGES[name]
    subset=panel[first:stop]
    assert plan["paid"] and plan["pins"]=={k:list(v) for k,v in PINS.items()}
    assert (plan["first"],plan["stop"],plan["workers"],plan["cap"])==STAGES[name]
    assert plan["commit"]==rev and plan["cases_sha256"]==SCHEDULE
    assert plan["tasks"]==[c["task"] for c in subset]
    assert plan["wording"]==[c["wording"] for c in subset]
    assert plan["hashes"]=={Path(f).name:v for f,v in INPUTS.items() if Path(f).name in ("run.py","shop.py","build.py","paid_eval.py")}
    return {c["task"]:c for c in subset}


def pilot(panel,rev):
    directory=ARCHIVE/"pilot"
    read=check.read
    cases=verify_plan("pilot",read(directory/"plan.json"),panel,rev)
    settled=read(directory/"settled.json")
    calls=check.lines(directory/"calls.jsonl")
    rows=check.lines(directory/"episodes.jsonl")
    assert len(rows)==len(cases)==6 and len(calls)==settled["calls"] and not settled["refused"]
    assert all(c.get("status")==200 and c.get("cost_reported") for c in calls)
    assert 0<settled["total"]<=1 and abs(sum(c["cost"] for c in calls)-settled["total"])<1e-7
    for row in rows:
        case=cases.pop(row["task"])
        assert row["label"]==LABEL and row["steps"] and not row["error"] and not row["crashes"]
        record=read(directory/"actions"/(row["episode"]+".json"))
        assert row==record["result"]
        record["inference"]=[[c["call"],c["model"],c["status"],c["cost"],True,None,c["reserved"]]
            for c in calls if c["episode"]==row["episode"]]
        check.replay(record,case)
    print("Six pilot episodes reconciled",settled,flush=True)


def rehearse(panel):
    path=ROOT/"forks/fork_2/dist/agent.py"
    assert sha256(path.read_bytes()).hexdigest()==PIN and path.read_bytes()==(path.parents[1]/"agent.py").read_bytes()
    code=compile(path.read_bytes(),str(path),"exec",dont_inherit=True)
    with tempfile.TemporaryDirectory() as work:
        base=Path(work)
        (base/"actions").mkdir()
        budget=runner.pe.Budget(1,160)
        for c in panel[:6]:
            row=runner.run_one(LABEL,code,c,base,budget,None)
            assert not row["error"] and row["calls"]>0 and not row["charged"]
        assert not budget.spent and not budget.refused
        print("Offline rehearsal",len(panel[:6]),"calls",budget.calls,"charged",budget.spent)


def main():
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["rehearse","dry","check","pilot","main"])
    parser.add_argument("--key-file",type=Path)
    args=parser.parse_args()
    name=args.stage
    paid=name in STAGES
    if paid!=bool(args.key_file):parser.error("Provide a key file only for paid stages")
    assert sum(v[3] for v in STAGES.values())==18
    panel,_=prior()
    if name=="rehearse":return rehearse(panel)
    rev=frozen()
    if name in ("check","main"):pilot(panel,rev)
    if name=="check":return
    if name=="pilot":
        assert not (ARCHIVE/"main").exists()
        dry=check.read(ARCHIVE/"dry/settled.json")
        assert dry["total"]==0 and not dry["refused"]
    if not ARCHIVE.exists():ARCHIVE.mkdir(mode=0o700)
    assert not (ARCHIVE/name).exists()
    first,stop,workers,cap=STAGES.get(name,STAGES["pilot"])
    argv=["run.py",str(ARCHIVE/name),"--start",str(first),"--stop",str(stop),"--workers",str(workers),"--cap",str(cap)]
    if paid:argv+=["--paid","--key-file",str(args.key_file)]
    with patch.object(sys,"argv",argv):runner.main()


if __name__=="__main__":main()
