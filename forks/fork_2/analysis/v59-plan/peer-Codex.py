"""Run the standard feature comparisons on a scratch file. Reuse pure results by exact content only."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import io, json, runpy, sys, tempfile

A=Path("forks/fork_2/analysis")
T=runpy.run_path(str(A/"v23-build/team.py"))
B=runpy.run_path("forks/fork_1/build_fork.py")
features=B["features"]
team=T["features"]
cache={}
def digest(p):
    return sha256(p.read_bytes()).digest()


def extract(p):
    h=digest(p)
    code=features(p)
    text={sha256(s.encode()).digest() for s in T["tools"]["paragraphs"](p.read_bytes())}
    assert digest(p)==h
    return h,(set(code[1]),text),code if p.parts[0]!="winners" else None


def lookup(path):
    p=Path(path)
    h=digest(p)
    return cache[h][0] if h in cache else team(p.read_bytes())


def original(p):
    h=digest(p)
    if h in cache and cache[h][1] is not None:return cache[h][1]
    return features(p)


def main(root):
    paths=[] if "--build-only" in sys.argv else sorted(Path("winners").rglob("agent.py"))
    paths.extend(Path(x) for x in T["tools"]["other_forks"](Path("forks/fork_2/agent.py"))+T["tools"]["CURRENT"])
    paths.extend(Path(x["artifact"]) for x in json.loads(B["SIX"].read_bytes())["candidates"])
    for other in B["LINES"]:
        if other=="fork_2":continue
        parent=Path("forks")/other
        paths.extend(parent.glob("agent_v*.py"))
        paths.append(parent/"dist/agent.py")
    unique={digest(p):p for p in paths if p.is_file()}
    with ProcessPoolExecutor(3) as pool:
        for i,(h,parsed,code) in enumerate(pool.map(extract,unique.values()),1):
            cache[h]=parsed,code
            if i%20==0 or i==len(unique): print("Covered",i,"of",len(unique),file=sys.stderr,flush=True)
    ready=root/"selected.json"
    if "--await" in sys.argv:
        import time
        for _ in range(3600):
            if ready.is_file() and (root/"team.txt").is_file() and (root/"team.txt").read_text().endswith("worst 0\n"):break
            time.sleep(2)
    assert ready.is_file(),ready
    spec=json.loads(ready.read_bytes())
    source=(root/"arms"/(spec["name"]+".py")).resolve()
    assert digest(source).hex()==spec["sha256"]
    assert (root/"arms/u58.py").read_bytes()==Path("forks/fork_2/agent_v58.py").read_bytes()
    primary=T["main"]
    primary.__globals__["read"]=lookup
    if "--build-only" not in sys.argv:
        with (root/"team.txt").open("x") as out,redirect_stdout(out):primary(source)
    lines=(root/"team.txt").read_text().splitlines()
    assert lines[0].startswith("artifact "+spec["sha256"]+" ") and lines[-1]=="worst 0"
    entry=B["main"]
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        dist=Path(folder).resolve()/"agent.py"
        def select(line):
            B["use_line"](line)
            entry.__globals__.update(SOURCE=source,DIST=dist)
        entry.__globals__.update(features=original,use_line=select)
        sys.argv=["build_fork.py","--line","fork_2"]
        with redirect_stdout(io.StringIO()) as buff:entry()
        report=json.loads(buff.getvalue())
        assert report["ok"] and dist.read_bytes()==source.read_bytes()
        report["artifact"]="scratch/"+source.name
        assert report["artifact_sha256"]==spec["sha256"]
        (root/"build.json").write_text(json.dumps(report,indent=1)+"\n")
    print("Verified",source.name,report["compared"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
