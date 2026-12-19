"""Use the v59 plan's exact prefix comparison with the revised, pinned generator."""
from pathlib import Path
import runpy,sys,json
A=Path("forks/fork_2/analysis")
L=runpy.run_path(str(A/"v59-plan/recorded-Codex.py"))
G=runpy.run_path(str(Path(__file__).with_name("resolve-Codex.py")))


def group(job):return L["group"](job)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    L["main"].__globals__.update(group=group,TR=G)
    print(json.dumps(L["main"](*map(Path,sys.argv[1:])),sort_keys=True))
