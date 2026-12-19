"""Would a second contact or a blanket refusal be equally safe? Test disposable changes only."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"limits-Codex.py"))
C=X["C"]
def compare(folder):
    m=json.loads((folder/"sources.json").read_bytes())
    files={k:folder/"arms"/(k+".py") for k in ("u50","ab")}
    for k,file in files.items():assert sha256(file.read_bytes()).hexdigest()==m["trials"][k]["sha256"]
    source=files["ab"].read_text()
    old="single=brief.get('messages')==1"
    assert source.count(old)==1
    extra=source.replace(old,"single=brief.get('messages') in (1,2)")
    start=source.index("            if (self.held_call=='Conditional payment not verified'")
    end=source.index("                self.decline_now(",start)
    blanket=source[:start]+"            if self.held_call=='Conditional payment not verified':\n"+source[end:]
    dest=folder/"adverse"
    dest.mkdir()
    for k,change in (("wide",extra),("stop",blanket)):
        files[k]=dest/(k+".py")
        files[k].write_text(change)
    rows={k:C["run"](file) for k,file in files.items()}
    for k in ("u50","ab"):
        assert json.loads(json.dumps(rows[k]))==json.loads((folder/"duty.json").read_bytes())["rows"][k]
    diff=C["X"]["C"]["compare"]
    changes={k:diff(rows["ab"],rows[k]) for k in ("wide","stop")}
    guards={k:X["isolate"](files[k],check=k=="ab") for k in ("ab","stop")}
    assert guards["ab"]!=guards["stop"]
    return dict(sha256={k:sha256(p.read_bytes()).hexdigest() for k,p in files.items()},
        guard=guards,changes=changes,examples={k:{i:[rows["ab"][i],r] for i,r in rows[k].items() if r!=rows["ab"][i]} for k in changes})

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    sys.argv.append("--duty")
    print(json.dumps(compare(Path(sys.argv[1])),sort_keys=True))
