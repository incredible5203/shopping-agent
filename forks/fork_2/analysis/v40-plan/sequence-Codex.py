"""Audit payment and edit decisions through longer conversations and both dispatch routes."""
from pathlib import Path
import runpy,json,sys
HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
M=load("permissions")
Y=load("follow")
M["groups"]["follow"]=Y["cases"]()
M["do"]["follow"]=M["K"]["exercise"]


def evaluate(path):
    return M["evaluate"](path)


def run(paths):
    M["run"].__globals__["evaluate"]=evaluate
    data=M["run"](paths)
    for name,row in data["arms"].items():
        for group,summary in row["groups"].items():
            base=data["arms"]["u39"]["groups"][group]["refs"]
            refs=dict(base,**summary["refs"])
            assert M["digest"]({k:data["records"][h] for k,h in refs.items()})==summary["digest"]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
