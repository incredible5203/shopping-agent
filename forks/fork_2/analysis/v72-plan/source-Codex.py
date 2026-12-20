"""Recompute the proposal from the freeze and compare all executable syntax outside two methods."""
from pathlib import Path
import ast,sys,gc,json,runpy
P=Path(__file__).parent
T=runpy.run_path(str(P/"trials-Codex.py"))
ARM="lpcdsf"
PIN="028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8"
def shape(src):
    node=ast.parse(src)
    signatures=sorted((f.name,ast.dump(f.args)) for f in ast.walk(node) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)))
    bodies={}
    for c in node.body:
        if isinstance(c,ast.ClassDef):
            for f in c.body:
                if isinstance(f,ast.FunctionDef) and (name:=c.name+"."+f.name) in ("Interview.note_reply","Runtime.act"):
                    assert name not in bodies
                    bodies[name]=T["H"](ast.dump(f))
                    f.body=[]
    return T["H"](ast.dump(node)),signatures,bodies
def run():
    read=lambda name:json.loads((P/(name+"-Codex.json")).read_bytes())
    frozen=(T["F"]/"agent_v71.py").read_text()
    manifest=read("sources")["trials"]
    assert set(manifest)==set(T["ARMS"])
    programs={k:T["build"](frozen,k) for k in manifest}
    for k,s in programs.items():
        n=len(s.encode())
        assert n<900000 and manifest[k]==dict(bytes=n,sha256=T["H"](s),room=899999-n)
        compile(s,k,"exec")
    layout=read("layout")
    assert json.loads(json.dumps(T["layout"](frozen)))==layout
    assert (layout["saved"],layout["lines"],layout["blocks"])==(1620,1248,2120)
    assert manifest[ARM]==dict(bytes=899806,room=193,sha256=PIN)
    before=shape(frozen)
    after=shape(programs[ARM])
    assert before[:2]==after[:2] and len(before[2])==2 and all(after[2][k]!=v for k,v in before[2].items())
    delta={a:v["bytes"]-manifest["layout"]["bytes"] for a,v in manifest.items()}
    for name in ("lp","lpc","lpcd","sf",ARM):assert delta[name]==sum(delta[k] for k in name)
    return dict(control=T["PIN"],candidate=manifest[ARM],programs=len(programs),delta=delta,
                signatures=len(before[1]),changed=sorted(before[2]),blocks=layout["blocks"],saved=layout["saved"])
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    gc.disable()
    try:print(json.dumps(run(),sort_keys=True))
    finally:gc.enable()
