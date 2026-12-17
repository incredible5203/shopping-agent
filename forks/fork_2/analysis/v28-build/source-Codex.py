"""Reproduce the v28 experiments from immutable v27 and check space, paths and source integrity."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
load = lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
SPACE, BARE, GRAPH, SCOPE = (load(k) for k in ("space","bare","graph","scope"))
SCALARS, CANDIDATE = load("scalars"), load("candidate")
S = SCOPE["M"]["S"]
snapshot = S["snapshot"]


def materialize(work):
    work.mkdir(parents=True,exist_ok=False)
    base = S["source"]()
    compact,details = SPACE["combined"](base)
    short,removed = BARE["bare"](compact)
    paths = GRAPH["main"](base,short)
    assert paths and all(not row.get("extra") and not row.get("error") for row in paths.values())
    assert len(short.encode())==897511
    saved = details["reduced"]+removed["saved"]
    assert saved==len(base.encode())-len(short.encode())
    lean,chains = SCALARS["scalars"](short)
    saved += chains["saved"]
    assert len(lean.encode())==896825
    lean,prompts=load("literals")["literals"](lean)
    saved+=prompts["saved"]
    assert len(lean.encode())==896488 and saved==len(base.encode())-len(lean.encode())
    change=CANDIDATE["apply"]
    sources = {"short":lean, "raw":change(base), "forced":SCOPE["forced"](short),
               "plain":SCOPE["change"](short,True), "early":SCOPE["change"](short),
               "slow":change(lean,decision=False), "proposed":change(lean)}
    assert sha256(sources["early"].encode()).hexdigest()=="7b3081ae1d0310490581a9abc6bd76a7c7cec9652096aa60339aa73f9e829d82"
    signatures=S["S"]["SIG"]
    def formatted(source):
        return [ast.dump(m) for m in ast.walk(ast.parse(source)) if isinstance(m,ast.JoinedStr)]
    original=signatures(base)
    before=formatted(base)
    for name,value in sources.items():
        compile(value,name,"exec")
        assert formatted(value)==before
        assert [x for x in signatures(value) if x[0]!="request_scope"]==original
        assert value.count("    def request_scope(self):")==int(name!="short")
        if name!="raw":
            assert len(value.encode())<900000
        target=work/(name+".py")
        target.write_text(value)
        assert target.read_bytes()==value.encode()
    return dict(control=snapshot(base),trials={k:snapshot(v) for k,v in sources.items()},
                original_signatures_preserved=len(original),unchanged_formatted_strings=len(before),
                savings=saved,reductions=details,empty_returns=removed,scalar_chains=chains,prompts=prompts,code_paths=paths,
                instruction_pairs=sum(x["pairs"] for x in paths.values()))


if __name__=="__main__":
    print(json.dumps(materialize(Path(sys.argv[1])),indent=2))
