"""Reuse the unchanged v28 comparison with a new pinned source in a private module."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"


def main(work,paid,scratch,manifest):
    candidate=work/"nf.py"
    assert sha256(candidate.read_bytes()).hexdigest()==manifest["trials"]["nf"]["sha256"]
    assert manifest["trials"]["nf"]["room"]==0
    runner=runpy.run_path(str(OLD/"preservation-Codex.py"))
    original=runner["read"]
    def pinned(path):
        data=original(path)
        if path==OLD/"source-Codex.json":
            assert data["trials"]["scr"]==manifest["trials"]["scr"]
            data["trials"]["scr"]=manifest["trials"]["nf"]
        return data
    runner["run"].__globals__["read"]=pinned
    return runner["run"](candidate,scratch,paid)


if __name__=="__main__":
    print(json.dumps(main(*(Path(s).resolve() for s in sys.argv[1:4]),json.loads(Path(sys.argv[4]).read_bytes())),indent=2))
