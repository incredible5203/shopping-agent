"""Use the repository builder with isolated input and output files, never freeze."""
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import io, json, runpy, sys

HERE=Path(__file__).resolve().parent
builder=runpy.run_path(str(HERE.parents[2]/"fork_1/build_fork.py"))
main=builder["main"]
state=main.__globals__
ac=Path(sys.argv[1]).resolve()
manifest=("revised-Codex.json" if {"r","e"} & set(ac.stem) else
          "extended-Codex.json" if "p" in ac.stem else "sources-Codex.json")
assert sha256(ac.read_bytes()).hexdigest()==json.loads((HERE/manifest).read_text())["trials"][ac.stem]["sha256"]
with TemporaryDirectory(dir=HERE) as trial:
    dist=Path(trial)/"agent.py"
    def select(line):
        assert line=="fork_2"
        builder["use_line"](line)
        state.update(SOURCE=ac,DIST=dist)
    state["use_line"]=select
    sys.argv=["build_fork.py","--line","fork_2"]
    with redirect_stdout(io.StringIO()) as buffer:
        main()
    result=json.loads(buffer.getvalue())
    assert result["ok"] and dist.read_bytes()==ac.read_bytes()
    result["artifact"]="scratch/"+ac.name
    print(json.dumps(result,indent=1))
