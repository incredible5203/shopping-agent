"""Recheck the cost of the new personal-payment interpretation on recorded authority fixtures."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
C=runpy.run_path("forks/fork_2/analysis/v59-plan/controls-Codex.py")
def main(root,arm):
    manifest=json.loads((root/"sources.json").read_bytes())["trials"]
    report={}
    for name in ("u70","first","quick",arm):
        path=root/"arms"/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==manifest[name]["sha256"]
        result=C["run"]("answers",path)["answers"]
        if name=="u70":base=result
        delta={k:v for k,v in result.items() if v!=base[k]}
        assert result==base|delta
        summary=C["C"]["stats"](result)
        report[name]=dict(summary=summary,rows=base if name=="u70" else delta)
        print(name,summary["clean"],len(delta),file=sys.stderr,flush=True)
    assert report[arm]["rows"]=={} and report["first"]==report["quick"]
    return report
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
