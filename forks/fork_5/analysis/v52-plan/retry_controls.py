"""Replay independent error, emergency and cost tests and evaluate controls with no tool aliases."""
from pathlib import Path
import json
import itertools
import tempfile
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retry52 as r
import challenge50 as old
import shared_guards as gu
import shared_probes as probes


def controls(api,m,path):
    t = api.T
    result = {}
    conditions = ("cancel","pending","block","partial","approval","notice","ask","stale","exhausted")
    result["emergency"] = {style+"/"+cond:old.emergency(t,m,style,cond)
                         for style in ("held","case",*old.INVALID) for cond in conditions}
    result["pages"] = [old.page(t,m,granted) for granted in (False,True)]
    result["faults"] = {}
    for i,fault in itertools.product((0,9,20),old.FAULTS):
        row = old.run(t,m,path,i,fault,"good")
        if fault == "reject-first":
            assert row["sent"]==1 and not row["terminal"] and row["steps"]==0
        else:
            assert len(row["terminal"])==1 and row["receipt"][-1]["pending"]
        assert not row["grade"] and not row["final"]
        result["faults"][str(i)+"/good/"+fault] = row
    result["aliases"] = {}
    for label,(name,description) in gu.DECLARATIONS.items():
        def change(fn):
            fn.update(name=name,description=description)
        for role, value in itertools.product(("none","wrong_map","false_refuse","buy","both_reversed"),("purchase","skip")):
            result["aliases"][f"{label}/{role}/{value}"]=probes.forced(m, role, value, change)
    return result


def launch(lab,out,arms):
    api=r.c.final.s
    api.init(lab)
    out.mkdir(exist_ok=True,parents=True)
    for arm in arms:
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"agent.py"
            path.write_text(r.trial(arm))
            m=api.h.load_agent(path,api.h.Clock(),None)
            result=controls(api,m,path)
            (out/(arm+".json")).write_text(json.dumps(result,sort_keys=True))
            print(arm,"errors and probes", {k:len(v) for k,v in result.items()}, flush=True)


if __name__=="__main__":
    launch(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),sys.argv[3:] or r.ARMS)
