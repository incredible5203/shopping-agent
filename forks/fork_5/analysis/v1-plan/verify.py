"""Reproduce the evidence, including synthetic failures. No paid calls."""
from pathlib import Path
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import challenges
import variants

def rerun(script, expected, *args):
    raw=subprocess.check_output([sys.executable,"-IB",str(HERE/script),*args],cwd=HERE,timeout=240)
    assert raw==(HERE/expected).read_bytes(), expected
    print("Matched", expected, flush=True)

def validate():
    m=json.loads((HERE/"matrix.json").read_text())
    assert len(m["sources"])==len({r["sha256"] for r in m["sources"].values()})==58
    assert len(m["cases"])==92
    assert m["sources"]["v0"]==dict(bytes=822023,sha256=variants.p.DIGEST)
    for k,groups in m["cases"].items():
        assert sorted(f for x in groups for f in x["variants"])==sorted(m["sources"]),k
    final=challenges.COMBINED+"hnzf"
    def select(k,f=final):
        return next(x["row"] for x in m["cases"][k] if f in x["variants"])
    for k in m["cases"]:
        r=select(k)
        assert r["ok"] is not False,(k,r)
        if k.startswith("money/"):
            assert r["models"]==len(r["tokens"])==sum(int(h[2]) for h in r["reservations"])
            assert r["calls"]<=60 and r["spend"]+r["unknown"]<=48855,k
            assert r["credit_stop"]==(k.split("/")[1] in ("limit","depleted","body")),k
    assert select("gate/fresh-price","PX")["actions"][-1]=="pay"
    assert select("gate/repaired","XR")["ok"] is False
    assert select("basket/alias","B")["ok"] is False
    assert select("gate/recover","PESXBIK")["ok"] is False
    assert select("full/yes","PEQSX")["ok"] is False
    assert select("money/always-afford")["tokens"]==[40,20]
    assert select("money/denied-approval")["actions"]==["leave"]
    assert select("money/charged-error")["spend"]==3000
    assert select("money/attempts")["models"]==1
    assert select("money/missing")["unknown"]==16000
    assert select("money/bad-usage")["spend"]==0
    assert select("money/malformed")["spend"]==4000
    assert select("money/temporary")["tokens"]==[40,40]
    data=json.loads((HERE/"challenges.json").read_text())
    assert data[challenges.COMBINED]["meter-surprise"]["spend"]==57700
    assert data[final]["meter-surprise"]["spend"]==41700
    for k,expected in {"different-grant":["contact","pay"], "different-currency":["contact"],
                       "crossed":[], "balanced-wrong":[], "two-valid":["pay"], "uncertain-exit":["pay"]}.items():
        assert [x["name"] for x in data[final][k]["actions"]]==expected
    assert not data[final]["uncertain-exit"]["finished"]
    print("Confirmed adverse alternatives, action and debit invariants, and unresolved termination.")

def links():
    for path in (HERE/"protocol.md",HERE.parents[1]/"README.md",HERE.parents[1]/"update-plan-agent-v1-Codex-2026-12-18.md"):
        for link in re.findall(r'\]\(([^)#]+)',path.read_text()):
            if not link.startswith("https://"):
                assert (path.parent/link).is_file(),link

if __name__=="__main__":
    assert __debug__
    variants.controls()
    rerun("history.py","history.json")
    rerun("diagnostics.py","dependencies.json","--map")
    rerun("diagnostics.py","diagnostics.json")
    if "--raw" in sys.argv:
        rerun("history.py","actions.jsonl","--extract")
        rerun("diagnostics.py","dimensions.json","--extract")
    rerun("challenges.py","challenges.json")
    rerun("trials.py","matrix.json")
    validate()
    links()
