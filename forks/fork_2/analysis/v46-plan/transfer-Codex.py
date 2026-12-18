"""Preserve the historical approval, choice, renewal and delivery-failure checks."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from tempfile import TemporaryDirectory
import sys,json,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
T=runpy.run_path(str(OLD/"transfer-Codex.py"))
C=runpy.run_path(str(OLD/"exceptions-Codex.py"))
P=C["P"]
read=P["read"]


def test(path):
    return C["run"](path)


def one(path):
    return T["one"](path)


def main(root):
    pins=read(HERE/"finalists-Codex.json")["trials"]
    keys=["u45","jkh"]
    paths=[root/(k+".py") for k in keys]
    for k,path in zip(keys,paths):assert sha256(path.read_bytes()).hexdigest()==pins[k]["sha256"]
    with TemporaryDirectory() as work:
        d=Path(work)
        manifest=d/"sources.json"
        renamed=dict(zip(("u44","rcg"),keys))
        for alias,key in renamed.items():(d/(alias+".py")).write_bytes((root/(key+".py")).read_bytes())
        manifest.write_text(json.dumps(dict(trials={k:pins[v] for k,v in renamed.items()})))
        T["main"].__globals__["one"]=one
        r=T["main"](d,manifest)
        prior=read(OLD/"transfer-Codex.json")
        assert all(r["reports"][k]==prior["reports"]["rcg"] for k in renamed)
        r["reports"]={renamed[k]:v for k,v in r["reports"].items()}
    old=read(OLD/"exceptions-Codex.json")
    expected=old["arms"]["rcg"]
    with ProcessPoolExecutor(2) as pool:
        a,b=pool.map(test,paths)
    assert a==b
    stats=P["stats"](a)
    assert stats=={k:expected[k] for k in stats}
    return dict(**r,exceptions=stats)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
