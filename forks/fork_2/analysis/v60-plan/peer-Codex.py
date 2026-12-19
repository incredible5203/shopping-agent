"""Use the v59 builder with an isolated scratch distribution and a bounded feature cache."""
from pathlib import Path
import runpy,sys,gc
b=runpy.run_path("forks/fork_2/analysis/v59-build/builder-Codex.py")
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    folder=Path(sys.argv[1])
    if not folder.exists():b["prepare"](folder)
    gc.disable()
    try:b["check"](folder,Path(sys.argv[2]),False)
    finally:gc.enable()
