"""Replay all 774 v50 decisions, retaining the first dispatch state without new helper calls."""
from pathlib import Path
import csv
import io
import sys
import json
from unittest.mock import patch
from collections import Counter

HERE = Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"v50")]
from transfer50 import b, drivers, load, expected


def run(lab):
    assert b.source("agent_v50.py") == b.approved() == b.source("agent.py") == b.source("dist/agent.py")
    t,_,_ = drivers(lab)
    path = b.FORK/"agent_v50.py"
    m = load(t,path)
    ref = expected()["pan"]
    old, view = m.Loom.dispatch_issue, m.Loom.order_view
    rows = []
    def capture(o):
        data = view(o)
        if active:
            active[-1].update(view_lines=dict(data[0]), payable=data[2], issues=list(data[-1]))
        return data
    def check(o,name,args):
        info = dict(step=o.step, contacts=o.msg_used, tool=name, args=args.copy(),
                    lines=dict(o.cart_lines), uncertain=bool(o.cart_uncertain),
                    seen=o.cart_seen_at, edited=o.cart_at, has_view=o.cart_view is not None,
                    recent=o.recent_cart is not None, gates=len(o.gate_ok),
                    items=[[i.name,i.qty,i.shelf] for i in o.items])
        active.append(info)
        try:
            result = old(o,name,args)
        finally:
            active.pop()
        info["issue"] = result
        checks.append(info)
        return result
    with patch.object(m.Loom,"dispatch_issue",check), patch.object(m.Loom,"order_view",capture):
        for case in t.panel():
            task,mode,form = case[:3]
            key = "/".join(case[:3])
            active,checks = [],[]
            r = t.run_one(m,path,case)
            assert r == ref[key] and not active
            blocked = [c for c in checks if c["issue"]]
            first = blocked[0] if blocked else checks[0] if checks else {}
            rows.append(dict(task=task,reader=mode,form=form,passed=int(r["grade"]),
                             end=(r["final"] or {}).get("decision","open"),disclosed=int(r["disclosed"]),
                             calls=r["calls"],steps=r["steps"],contacts=r["contacts"],checks=len(checks),
                             rejected=len(blocked),veto="|".join(r["veto"]),veto_events=sum(r["veto"].values()),
                             first_issue=first.get("issue",""),sample=json.dumps(first,sort_keys=True),actions=r["actions"]))
    assert len(rows)==len(ref)==774
    print(Counter((r["end"],r["veto"],r["first_issue"]) for r in rows if not r["passed"]))
    stream = io.StringIO()
    w = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return stream.getvalue()


if __name__ == "__main__":
    text=run(Path(sys.argv[1]).resolve())
    path=HERE/"routes.csv"
    if "--record" in sys.argv:
        path.write_text(text)
    assert text==path.read_text()
