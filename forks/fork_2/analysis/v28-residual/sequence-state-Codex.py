"""Causal interventions with the fixture's known semantics, never a production parser."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sequence-Codex.py"))
A=S["A"]
pins=S["pins"]


def evaluate(job):
    path,flags=job
    assert sha256(path.read_bytes()).hexdigest()==pins["sprh"]["sha256"]
    agent=A["F"]["load"](str(path))
    cls=agent[0].Loom
    intake,reply=cls.read_budget,cls.note_reply
    def read_budget(self,brief):
        result=intake(self,brief)
        if "i" in flags:
            self.pay_term=(ceiling,False)
        return result
    def note_reply(self,*args,**kwargs):
        term=self.pay_term
        result=reply(self,*args,**kwargs)
        if self.reply_failed:return result
        words=self.shopper_words[-1]
        if ("t" in flags and words in ("Brown is fine.","Yes, proceed.")) or "x" in flags:
            self.pay_term=term
        if "v" in flags and self.mandate=="" and words=="Please pay now.":
            self.mandate=None
        return result
    cls.read_budget=read_budget
    cls.note_reply=note_reply
    rows={}
    for name,spec in S["scenarios"]().items():
        ceiling=int(name.split("/")[0])
        for multi in (False,True):
            for route in ("direct","finish"):
                row=A["execute"](agent,spec,multi,route)
                rows[f"{name}/{int(multi)}/{route}"]=row
    return flags,rows


def main(root):
    flags=["control","i","t","v","it","iv","tv","itv","ixv"]
    with ProcessPoolExecutor(max_workers=3) as pool:
        data=dict(pool.map(evaluate,[(root/"sprh.py",f if f!="control" else "-") for f in flags]))
    baseline=data.pop("-")
    reference=json.loads((HERE/"sequence-Codex.json").read_bytes())["arms"]["sprh"]
    assert S["digest"](baseline)==reference["digest"]
    results={}
    for name,rows in data.items():
        changes=[k for k,r in rows.items() if r["ok"] and not baseline[k]["ok"]]
        lost=[k for k,r in rows.items() if not r["ok"] and baseline[k]["ok"]]
        observable=lambda row:{k:v for k,v in row.items() if k!="detail"}
        changed_wins=[k for k in rows if baseline[k]["ok"] and observable(baseline[k])!=observable(rows[k])]
        results[name]=dict(correct=sum(r["ok"] for r in rows.values()),gains=changes,losses=lost,
                           changed_wins=changed_wins,digest=S["digest"](rows))
    minimal={}
    for k,row in baseline.items():
        if row["ok"]:continue
        solves=[f for f in results if "x" not in f and k in results[f]["gains"]]
        minimal[k]=[f for f in solves if not any(set(other)<set(f) for other in solves)]
    assert results["ixv"]["losses"]
    return dict(control=reference["digest"],arms=results,minimal=minimal,
                note="Injected terms and replies use known fixture intent. No inference about recognizing unseen strings.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
