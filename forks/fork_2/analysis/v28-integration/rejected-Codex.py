"""Reproduce the rejected reflow, locating raw compiler differences under identical syntax."""
from hashlib import sha256
from pathlib import Path
from types import CodeType
import ast, json, runpy, sys

HERE=Path(__file__).resolve().parent


def differences(left,right):
    assert ast.dump(ast.parse(left))==ast.dump(ast.parse(right))
    def walk(a,b):
        assert a.co_qualname==b.co_qualname
        if a.co_code!=b.co_code or a.co_exceptiontable!=b.co_exceptiontable:
            yield dict(name=a.co_qualname,accepted=len(a.co_code),rejected=len(b.co_code),
                       instructions=a.co_code!=b.co_code,exception_table=a.co_exceptiontable!=b.co_exceptiontable)
        parts=lambda c:[x for x in c.co_consts if isinstance(x,CodeType)]
        for ca,cb in zip(parts(a),parts(b),strict=True):
            yield from walk(ca,cb)
    return list(walk(compile(left,"<candidate>","exec"),compile(right,"<candidate>","exec")))


def run(root):
    data=json.loads((HERE/"source-Codex.json").read_bytes())["trials"]
    mod=runpy.run_path(str(HERE/"base-Codex.py"))
    excluded=set(mod["KEEP_BREAKS"])
    mod["KEEP_BREAKS"].clear()
    def read(label):
        raw=(root/(label+".py")).read_bytes()
        assert sha256(raw).hexdigest()==data[label]["sha256"]
        return raw.decode()
    reports={}
    for initial,chosen in (("base","lean"),("compact","combined")):
        accepted=read(chosen)
        rejected,_=mod["reduce_source"](read(initial))
        failed=differences(accepted,rejected)
        assert len(failed)==20 and len(accepted)-len(rejected)==512
        assert {r["name"].split(".<locals>")[0] for r in failed}==excluded
        reports[chosen]=dict(rejected_sha256=sha256(rejected.encode()).hexdigest(),
                             accepted_sha256=data[chosen]["sha256"],bytes_restored=512,
                             same_ast=True,units=failed)
    assert reports["lean"]["units"]==reports["combined"]["units"]
    return reports


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
