"""Reapply the exact-prefix replay with the frozen v63 and regenerated proposed bytes."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
A=Path("forks/fork_2/analysis")
L=runpy.run_path(str(A/"v59-plan/recorded-Codex.py"))
G=runpy.run_path(str(Path(__file__).with_name("generate-Codex.py")))


def group(job):return L["group"](job)


def main(path,archive):
    raw=(A.parent/"agent_v63.py").read_text()
    assert sha256(raw.encode()).hexdigest()==G["PIN"] and G["build"](raw,path.stem)==path.read_text()
    history=L["HISTORY"]
    with ProcessPoolExecutor(3) as pool:
        rows=[row for batch in pool.map(group,[(path,archive,name) for name in history]) for row in batch]
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),totals=L["stats"](rows),
                by_cell={k:L["stats"]([x for x in rows if x["cell"]==k]) for k in history},episodes=rows)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
