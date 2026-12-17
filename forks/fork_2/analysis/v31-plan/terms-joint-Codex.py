"""Cross-check the pinned combined trial against the independent payment traces."""
from pathlib import Path
from hashlib import sha256
import runpy,sys,json

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())
C=load("terms-check")
L=load("terms-loops")
T=C["T"]
PIN="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"


def main(file=None):
    text=T["source"]()
    for module in ("denial","property","terms"):
        text=load(module)["trial"](text)
    if file:assert text.encode()==Path(file).read_bytes()
    assert sha256(text.encode()).hexdigest()==PIN==read("sources")["trials"]["dpt"]["sha256"]
    agent=C["M"]["BUILD"](text)
    carts,loops=read("terms-check"),read("terms-loops")
    report={}
    for name in ("original","fresh","units","channels","recovery","late"):
        store=carts if name not in ("recovery","late") else loops
        fn=C[{"original":"existing"}.get(name,name)] if store is carts else L[{"recovery":"loops"}.get(name,name)]
        rows=json.loads(json.dumps(fn(agent)))
        ref=store["arms"]["rl"][name]
        if name not in ("units","channels"):
            index=ref["rows" if store is carts else "traces"]
            ref={k:store["legend"][key] for k,key in index.items()}
        assert ref.keys()==rows.keys()
        changed={k:[ref[k],v] for k,v in rows.items() if v!=ref[k]}
        assert not changed,(name,list(changed))
        report[name]=dict(rows=len(rows),sha256=C["hashof"](rows),differences=changed)
    return dict(sha256=PIN,bytes=len(text.encode()),against=carts["arms"]["rl"]["pin"],panels=report)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*sys.argv[1:]),indent=1))
