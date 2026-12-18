"""Use the original repository gates, historical replays and matched state oracles with v33 pins."""
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import io, json, runpy, sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v33-plan"
C = runpy.run_path(str(HERE/"capacity-Codex.py"))
READ = lambda p:json.loads(p.read_bytes())


def build(path):
    builder = runpy.run_path(str(HERE.parents[2]/"fork_1/build_fork.py"))
    main = builder["main"]
    state = main.__globals__
    with TemporaryDirectory(dir=HERE) as trial:
        dist = Path(trial)/"agent.py"
        def select(line):
            assert line == "fork_2"
            builder["use_line"](line)
            state.update(SOURCE=path,DIST=dist)
        state["use_line"] = select
        sys.argv = ["build_fork.py","--line","fork_2"]
        with redirect_stdout(io.StringIO()) as buffer:
            main()
        result = json.loads(buffer.getvalue())
        assert result["ok"] and dist.read_bytes() == path.read_bytes()
        result["artifact"] = "scratch/"+path.name
        return result


def paired(path,work,paid,pins):
    old = runpy.run_path(str(HERE.parent/"v28-followup/preservation-Codex.py"))
    reference = READ(OLD/"paired-final-Codex.json")["prior"]
    assert reference["tested"] == pins["control"]
    assert reference["results"] == READ(HERE.parent/"v28-build/preservation-Codex.json")["results"]
    def inputs(p):
        if p == HERE.parent/"v28-build/preservation-Codex.json":
            return reference
        data = READ(p)
        if p == HERE.parent/"v28-followup/source-Codex.json":
            data["trials"]["scr"] = pins["trials"][path.stem]
        return data
    old["run"].__globals__["read"] = inputs
    return old["run"](path,work,paid)


def group(job):
    return original_group(job)


def run(mode,root,manifest,*args):
    global original_group
    pins = READ(manifest)
    assert pins["control"] == C["PIN"]
    for name,pin in pins["trials"].items():
        raw = (root/(name+".py")).read_bytes()
        assert len(raw) == pin["bytes"] < 900000 and sha256(raw).hexdigest() == pin["sha256"]
    assert pins["trials"]["base"]["sha256"] == pins["control"]
    final = root/(pins["selected"]+".py")
    if mode == "build":
        return build(final)
    if mode == "paired":
        return paired(final,*map(lambda path:Path(path).resolve(),args),pins)
    if mode == "replay":
        labels = args[0].split(",")
        spec = runpy.run_path(str(OLD/"replay-Codex.py"))
        spec["S"]["PIN"] = C["PIN"]
        original_group = spec["group"]
        spec["replay"].__globals__["group"] = group
        return spec["replay"](root,pins,labels,list(map(Path,args[2:])),int(args[1]))
    raise ValueError(mode)


if __name__ == "__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve(),Path(sys.argv[3]),*sys.argv[4:]),indent=1))
