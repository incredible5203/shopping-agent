"""Use the established peer runner, retaining only two decoded peer feature sets at a time."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,gc
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    b=runpy.run_path("forks/fork_2/analysis/v59-build/builder-Codex.py")
    idx,path=map(Path,sys.argv[1:])
    if not idx.exists():b["prepare"](idx)
    b["check"].__globals__["decode"]=lru_cache(2)(b["decode"].__wrapped__)
    gc.disable()
    try:b["check"](idx,path,False)
    finally:gc.enable()
