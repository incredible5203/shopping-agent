"""Verify the frozen baseline and selected trial on both sets of public shops."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
from itertools import product
from hashlib import sha256

F=Path("forks/fork_2")
A=F/"analysis"
P=A/"v52-plan"
U=runpy.run_path(str(P/"stores-Codex.py"))
H=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def verify(root,build,source):
    shop=runpy.run_path(str(build/"independent-Codex.py"))
    orig=json.loads((build/"independent-Codex.json").read_bytes())["rows"]["v52"]
    controls=json.loads((P/"stores-Codex.json").read_bytes())["rows"]
    shops=controls["u51"]|controls["ab"]
    assert source.read_bytes()==(root/"arms/u52.py").read_bytes()
    selected=root/"arms/as.py"
    assert sha256(selected.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["as"]["sha256"]
    out={}
    for arm,path in (("u52",source),("as",selected)):
        current=U["run"](path)
        assert current==shops
        agent=U["F"]["F"]["load"](str(path))
        observed={f"{w}/{n}/{i}/{reply}":shop["play"](agent,w,n,fee,*shop["REPLIES"][reply])
             for w,n,(i,fee),reply in product(shop["SHAPES"],(False,True),enumerate(((0,0),(46,13))),shop["REPLIES"])}
        if arm=="u52":assert observed==orig
        summary=shop["summarize"]({"v51":orig,"v52":observed})
        changed=summary["changes"]
        assert changed==sorted(k for k in observed if arm=="as" and k.endswith("/other"))
        out[arm]=dict(notice=H(current),spools=H(observed),totals=summary["totals"]["v52"],
                      changes={k:observed[k] for k in changed})
    return out


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else A/"v52-build",
                            Path(sys.argv[3]) if len(sys.argv)>3 else F/"agent_v52.py"),sort_keys=True))
