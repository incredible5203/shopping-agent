"""Confirm that every comparison input at the v47 plan commit remains covered by the local builder."""
from pathlib import Path
import json,re,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OLD="3460adfdf7c16ed20d73a08e2ed525be5d16ff1b"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT).decode().strip()


def check():
    builder=runpy.run_path(str(ROOT/"forks/fork_1/build_fork.py"))
    sources=builder["LINES"]
    originals=[sources["fork_2"][k] for k in ("control","ancestor")]
    team=[row["artifact"] for row in json.loads(git("show",OLD+":miners/six-candidates.json"))["candidates"]]
    others=["forks/"+k for k in sources if k!="fork_2"]
    files=git("ls-tree","-r","--name-only",OLD,"--",*others).splitlines()
    peers=[p for p in files if re.fullmatch(r"forks/fork_\d+/(?:agent_v\d+|dist/agent)\.py",p)]
    checks=originals+team+peers
    assert len(set(checks))==len(checks)==62
    support=["forks/fork_1/build_fork.py","candidate_structure.py","miners/six-candidates.json","release/identity-list.json"]
    old={line.split("\t")[1]:line.split()[2] for line in git("ls-tree","-r",OLD,"--",*checks,*support).splitlines()}
    present=checks+support
    blobs=dict(zip(present,git("hash-object","--",*present).splitlines(),strict=True))
    coverage={}
    for path in checks+support:
        if old[path]==blobs[path]:
            cover=path
        else:
            assert path.endswith("/dist/agent.py"),path
            cover=next(p for p in peers if p.startswith(path.split("/dist/")[0]+"/agent_v") and blobs[p]==old[path])
        coverage[path]=dict(blob=old[path],covered_by=cover)
    return dict(control=OLD,comparisons=len(checks),inputs=coverage)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(check(),indent=1))
