"""Isolate optional whitespace savings. Write no replacement source."""
from hashlib import sha256
from pathlib import Path
import ast,io,json,runpy,sys,tokenize

L=runpy.run_path("forks/fork_2/analysis/v47-plan/layout-Codex.py")
H=lambda data:sha256(data).hexdigest()


def inspect(path):
    old=path.read_text()
    lines=old.splitlines(keepends=True)
    changes={}
    for t in tokenize.generate_tokens(io.StringIO(old).readline):
        row,col=t.start
        op=t.string
        if row in changes or t.type!=tokenize.OP or op not in ("=","==","!=","+=","-=","<=",">=","+","-","*","/","|","&","<",">"):continue
        line=lines[row-1]
        if not line[:col].strip() or line[col-1:col+len(op)+1]!=" "+op+" ":continue
        lines[row-1]=line[:col-1]+op+line[col+len(op)+1:]
        changes[row]=col,op
    new="".join(lines)
    assert L["tokens"](old)==L["tokens"](new)
    assert ast.dump(ast.parse(old))==ast.dump(ast.parse(new))
    def code(t):return L["code"](compile(t,"agent.py","exec",dont_inherit=True))
    assert code(old)==code(new)
    for row,(col,op) in changes.items():
        line=lines[row-1]
        lines[row-1]=line[:col-1]+" "+op+" "+line[col-1+len(op):]
    assert "".join(lines)==old
    return dict(control=H(old.encode()),sha256=H(new.encode()),bytes=len(new.encode()),
                saved=len(old.encode())-len(new.encode()),count=len(changes),sites=H(json.dumps(changes).encode()))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    print(json.dumps({arm:inspect(root/"arms"/(arm+".py")) for arm in ("u57","bct")},sort_keys=True))
