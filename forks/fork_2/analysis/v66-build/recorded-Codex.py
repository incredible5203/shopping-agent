"""Use the recorded-prefix runner with the reopened and independently pinned generator."""
from pathlib import Path
import runpy,sys,json
R=runpy.run_path("forks/fork_2/analysis/v66-plan/recorded-Codex.py")
R["main"].__globals__["G"]=runpy.run_path(str(Path(__file__).with_name("refine-Codex.py")))
def group(job):return R["L"]["group"](job)


R["main"].__globals__["group"]=group
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(R["main"](*map(Path,sys.argv[1:])),sort_keys=True))
