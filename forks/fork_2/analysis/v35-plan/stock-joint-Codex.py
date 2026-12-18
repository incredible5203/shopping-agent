"""Reconstruct the proposed five-component scratch comparison from the v34 pin."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
load=lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
A,E,C,S=map(load,("conditions","entry","choice","stock-veto"))


def assemble(control,dest):
    raw=A["control"](control)
    code=A["CAPACITY"]["compact"](raw,5)
    operations=dict(q=lambda t:A["quote"](t,"mask"), a=lambda t:A["retain"](t,"turns"),
                    s=S["apply"], e=E["pending"], c=C["apply"])
    def chain(steps):
        text=code
        for key in steps:
            text=operations[key](text)
        return text
    proposed=chain("qasec")
    assert proposed==chain("csaeq")
    result={}
    dest.mkdir(parents=True,exist_ok=True)
    for name,source in (("base",raw),("qasec",proposed)):
        data=source.encode()
        assert len(data)<900000
        target=dest/(name+".py")
        compile(data,str(target),"exec")
        target.write_bytes(data)
        result[name]=dict(bytes=len(data),sha256=sha256(data).hexdigest())
    return result


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(assemble(*map(Path,sys.argv[1:])),indent=1))
