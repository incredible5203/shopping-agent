from pathlib import Path
import sys,runpy,json
from hashlib import sha256
R=runpy.run_path(str(Path(__file__).with_name("returns-Codex.py")))
def combined(s,limit=165):
    r,first=R["simplify"](s,"expr",limit)
    n,second=R["simplify"](r,"fall",limit)
    g,third=R["reserve"](n)
    delta=R["audit"](s,g)
    assert not [d for d in delta if d["added"]]
    return g,dict(expr=first,fall=second,guards=third,guard_saving=sum(v["saved"] for v in third),reduced=len(s.encode())-len(g.encode()),delta=delta)
if __name__=="__main__":
    path=Path(sys.argv[1])
    s=path.read_text()
    assert sha256(s.encode()).hexdigest()==R["PIN"]
    changed,stat=combined(s)
    Path(sys.argv[2]).write_text(changed)
    print(json.dumps(dict(control=R["PIN"],built=sha256(changed.encode()).hexdigest(),size=len(changed.encode()),**stat),indent=2))
