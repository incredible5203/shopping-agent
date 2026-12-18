"""Repeat all 540 controlled product probes and 292 checkout paths. No model replay."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"paid-Codex.py"))
C=runpy.run_path(str(HERE/"checkout-Codex.py"))
H=lambda raw:sha256(raw).hexdigest()


def main(file,manifest,extract,proof):
    assert H(file.read_bytes())==manifest["trials"][manifest["selected"]]["sha256"]
    panel,_,tasks=P["load"]()
    agent=P["F"]["load"](str(file))
    probes={}
    for c in panel:
        k=c["task"]
        probes[k]=P["probe"](agent,c,tasks[k])
    clean=lambda obj:json.loads(json.dumps(obj,sort_keys=True))
    changed=[k for k in probes if clean(probes[k])!=extract["tasks"][k]["probe"]]
    result=C["results"](agent)
    assert result.keys()==proof["base"].keys()
    different={k:r for k,r in result.items() if clean(r)!=proof["base"][k]}
    return dict(probes=len(probes),changed_probes=changed,checkouts=len(result),checkout_changes=different,
                controls=H(json.dumps(probes,sort_keys=True).encode()),candidate=H(file.read_bytes()))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),*(json.loads(Path(p).read_bytes()) for p in sys.argv[2:])),sort_keys=True))
