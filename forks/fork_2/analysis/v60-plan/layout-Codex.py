"""Reversible spaces with identical tokens, syntax, executable instructions and line mappings."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import ast,sys,json,runpy,io,tokenize
A=Path("forks/fork_2/analysis")
L=runpy.run_path(str(A/"v47-plan/layout-Codex.py"))
PIN="18c26f49e829db492aae60e662458411b8fe289c0757f81e6eb03590558ea66a"
H=lambda x:sha256(x.encode()).hexdigest()


@lru_cache(1)
def layout(original):
    assert H(original)==PIN
    lines=original.splitlines(True)
    ops,ret,joins=[],[],[]
    for t in tokenize.generate_tokens(io.StringIO(original).readline):
        if t.type!=tokenize.OP:continue
        row,col=t.start
        line=lines[row-1]
        if t.string in ("//","|=",":=","**","+","-","*","/","==","!=","<",">","<=",">=","|","&","+=","-=","="):
            if line[:col].strip() and line[col-1:t.end[1]+1]==" "+t.string+" ":
                ops.extend([(row,col-1),(row,t.end[1])])
        if t.string in ("{","[","(") and line[:col].endswith("return "):ret.append((row,col-1))
        if t.string in (")","]","}") and line[col+1:].startswith((" and "," or "," if "," else ")):joins.append((row,col+1))
    candidates=list(dict.fromkeys(ops+ret+joins))
    cuts=sorted(candidates[:1300])
    for i,c in reversed(cuts):
        line=lines[i-1]
        assert line[c]==" "
        lines[i-1]=line[:c]+line[c+1:]
    new="".join(lines)
    assert L["tokens"](original)==L["tokens"](new)
    assert ast.dump(ast.parse(original))==ast.dump(ast.parse(new))
    code=lambda t:L["code"](compile(t,"agent.py","exec",dont_inherit=True))
    assert code(original)==code(new)
    for i,c in cuts:
        line=lines[i-1]
        lines[i-1]=line[:c]+" "+line[c:]
    assert "".join(lines)==original
    return new,dict(sha256=H(new),control=PIN,bytes=len(new.encode()),saved=len(cuts),lines=len({i for i,c in cuts}),
                    sites=H(json.dumps(cuts)),available=len(candidates))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(layout(Path(sys.argv[1]).read_text())[1],sort_keys=True))
