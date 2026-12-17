"""Keep a simple exit with its guard. Reject executable, constant or syntax tree differences."""
from hashlib import sha256
from pathlib import Path
import ast,json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
I=runpy.run_path(str(HERE.parent/"v28-integration/independent-Codex.py"))
UNCHANGED={"request_scope","note_reply","read_budget","act","reducing","refresh_checkout","proven_basket",
           "cart_args","record_spending","purchase_hold","gate"}
BOUND=116


def layout(src):
    tree=ast.parse(src)
    lines=src.splitlines(keepends=True)
    skip=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.FunctionDef) and node.name in UNCHANGED:
            skip.update(range(node.lineno,node.end_lineno+1))
    changed=[]
    for node in ast.walk(tree):
        if (not isinstance(node,ast.If) or node.lineno in skip or len(node.body)!=1 or node.orelse
                or node.end_lineno!=node.lineno+1 or node.body[0].lineno!=node.end_lineno):
            continue
        i=node.lineno
        a,b=lines[i-1:i+1]
        if not a.lstrip().startswith("if ") or not a.endswith(":\n"):continue
        command=node.body[0]
        if not (isinstance(command,(ast.Break,ast.Continue)) or isinstance(command,ast.Return)
                and (command.value is None or isinstance(command.value,(ast.Name,ast.Constant))
                     or b.strip() in ("return []","return {}"))):continue
        merged=a[:-1]+" "+b.lstrip()
        if len(merged.rstrip())>BOUND:continue
        changed.append((a.strip(),b.strip()))
        lines[i-1:i+1]=[merged,""]
    return "".join(lines),changed


def proof(a,b):
    def signature(text):
        code=compile(text,"<trial>","exec")
        return dict(tree=I["ast_digest"](ast.parse(text)),code=I["code_digest"](code,False))
    x,y=signature(a),signature(b)
    assert x==y,(x,y)
    return x


def main(root):
    root.mkdir(exist_ok=False,parents=True)
    get=S["load"]
    base=S["base"]()
    compact,guards=layout(base)
    before=S["snapshot"](base)
    reduction=before["bytes"]-len(compact.encode())
    print(len(guards),reduction,file=sys.stderr,flush=True)
    incoming=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]
    changes=dict(e=get("edit-end")["change"],p=S["package"],c=get("coverage")["change"],t=get("reserve")["change"])
    def change(source,seq):
        for k in seq:source=changes[k](source)
        return source
    arms={}
    verified={}
    # Compare against an independently assembled, unformatted copy for every group.
    for name,seq in (("base",""),("all","epct"),("basket","ect"),("rights","et"),("amount","ept")):
        a=change(base,seq)
        if seq:
            ordinary=S["load"]("edit-refine")["change"](base)
            assert S["snapshot"](change(ordinary,seq[1:]))["sha256"]==incoming[seq]["sha256"]
        result,merged=layout(a)
        assert merged==guards and result==change(compact,reversed(seq))
        key=name if seq else "lean"
        if not seq:
            (root/"base.py").write_text(base)
            arms[name]=dict(**before,methods=[])
        (root/(key+".py")).write_text(result)
        arms[key]=dict(**S["snapshot"](result),methods=incoming[seq or "base"]["methods"])
        assert len(a.encode())-arms[key]["bytes"]==reduction
        print(key,arms[key]["bytes"],file=sys.stderr,flush=True)
        verified[key]=dict(before=S["snapshot"](a),equivalence=proof(a,result))
    # A missing guard must be detected even when it still compiles.
    changed=compact.replace("if self.mandate:","if False and self.mandate:",1)
    assert changed!=compact
    try:proof(compact,changed)
    except AssertionError:pass
    else:raise AssertionError("altered condition escaped comparison")
    return dict(control=before,characters=BOUND,guards=len(guards),saved=reduction,
                changed_guard_detected=True,proof=verified,trials=arms)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
