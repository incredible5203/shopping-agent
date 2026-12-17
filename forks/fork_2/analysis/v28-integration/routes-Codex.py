"""Measure the internal work on the same batches used by runtime-Codex.py."""
import json,runpy,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE.parent/"v28-followup/loop-Codex.py"))
PINS=json.loads((HERE/"source-Codex.json").read_bytes())["trials"]


def measure(path):
    agent=L["F"]["load"](str(path))
    filename=agent[0].agent_main.__code__.co_filename
    records={}
    for group in ("preserved","initial","dialogue"):
        counts=Counter()
        def count(frame,event,arg):
            if event=="call" and frame.f_code.co_filename==filename:
                counts[frame.f_code.co_name]+=1
        expected=L["batch"](agent,group)[1]
        sys.setprofile(count)
        try:
            actual=L["batch"](agent,group)[1]
        finally:
            sys.setprofile(None)
        assert expected==actual and counts["read_budget"]>0
        counts["_observation"]+=counts.pop("_obs",0)
        keys=("read_budget","request_scope","note_reply","record_spending","purchase_hold",
              "finish","decline_hold","can_refuse","act","purchase_duty_hold","role","held_cart")
        records[group]=dict(calls=sum(counts.values()),selected={k:counts[k] for k in keys},
                            signature=sha256(json.dumps(counts,sort_keys=True).encode()).hexdigest())
    return records


def main(root):
    data={}
    for name in ("base","lean","odank","compact","combined"):
        path=root/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==PINS[name]["sha256"]
        data[name]=measure(path)
    assert data["base"]==data["lean"]
    assert data["odank"]==data["compact"]==data["combined"]
    return data


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
