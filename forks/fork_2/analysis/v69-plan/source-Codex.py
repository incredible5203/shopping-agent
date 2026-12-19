"""Independently verify the freeze, size, layout, program manifest and source boundary."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,ast,gc
D=Path(__file__).parent
F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(D/"trials-Codex.py"))
PIN="19364103da998354b8904427e93f8c55e4b1879243f4b54b2cbced0962b87b7b"

def shape(src):
    node=ast.parse(src)
    signatures=sorted((f.name,ast.dump(f.args)) for f in ast.walk(node) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)))
    m,=[f for c in node.body if isinstance(c,ast.ClassDef) and c.name=="Interview"
        for f in c.body if isinstance(f,ast.FunctionDef) and f.name=="note_reply"]
    body=ast.dump(m)
    m.body=[]
    return ast.dump(node),signatures,body

def run(root):
    read=lambda name:json.loads((root/(name+"-Codex.json" if (root/(name+"-Codex.json")).is_file() else name+".json")).read_bytes())
    frozen=(F/"agent_v68.py").read_text()
    assert len(frozen.encode())==899729 and T["H"](frozen)==T["PIN"]
    if "--working" in sys.argv:assert (F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()==frozen.encode()
    manifest=read("sources")
    programs=T["programs"](frozen)
    assert set(programs)==set(manifest["trials"]) and T["H"](programs["base"])==manifest["control"]
    for k,v in programs.items():
        n=len(v.encode())
        assert n<900000 and manifest["trials"][k]==dict(sha256=T["H"](v),bytes=n,room=899999-n)
        if (root/"arms").exists():assert (root/"arms"/(k+".py")).read_bytes()==v.encode()
    layout=read("layout")
    assert json.loads(json.dumps(T["layout"](frozen)))==layout
    assert (layout["saved"],layout["lines"],layout["blocks"])==(1490,1245,2114)
    selected=programs["htcbyn"]
    assert T["H"](selected)==PIN and len(selected.encode())==899931
    before=shape(frozen)
    after=shape(selected)
    assert before[:2]==after[:2] and before[2]!=after[2]
    base=programs["layout"]
    delta={}
    for name in ("h","t","ht","c","htc","b","y","by","v","n","byn","htcbyv","htcbyn"):
        delta[name]=len(programs[name].encode())-len(base.encode())
    # Compact the baseline once. A second pass also compresses newly inserted guards.
    for left,right in (("htc","byn"),("byn","htc")):
        assert T["build"](programs[left],right,packed=True)==selected
    again=T["build"](programs["byn"],"htc")
    assert again!=selected and T["pack"](selected)==T["pack"](again)
    assert ast.dump(ast.parse(again))==ast.dump(ast.parse(selected))
    return dict(control=T["PIN"],candidate=manifest["trials"]["htcbyn"],programs=len(programs),delta=delta,
                double_pass_bytes=len(again.encode()),signatures=len(before[1]),changed=["Interview.note_reply"],blocks=layout["blocks"],saved=layout["saved"])

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    gc.disable()
    try:print(json.dumps(run(Path(sys.argv[1])),sort_keys=True))
    finally:gc.enable()
