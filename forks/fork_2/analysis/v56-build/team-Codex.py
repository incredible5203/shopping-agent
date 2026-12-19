"""Invoke the unmodified team comparison. Share only identical inputs within this offline study."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json

T=runpy.run_path("forks/fork_2/analysis/v23-build/team.py")
original=T["features"]
FOLDER=None


def read(path):
    data=Path(path).read_bytes()
    h=sha256(data).hexdigest()
    filename=FOLDER/(h+".json")
    if filename.exists():
        a,b=json.loads(filename.read_bytes())
        return set(a),{bytes.fromhex(t) for t in b}
    result=original(data)
    filename.write_text(json.dumps([sorted(result[0]),sorted(x.hex() for x in result[1])]))
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    source=Path(sys.argv[1])
    FOLDER=Path(sys.argv[2])
    FOLDER.mkdir(parents=True,exist_ok=True)
    T["main"].__globals__["read"]=read
    T["main"](source)
