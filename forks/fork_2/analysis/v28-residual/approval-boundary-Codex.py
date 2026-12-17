"""Separate a condition-only request from approval and explicit price-waiver questions."""
from pathlib import Path
import itertools,json,runpy,sys
from hashlib import sha256

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sequence-Codex.py"))
P,A=S["P"],S["A"]
pins=json.loads((HERE/"refine-Codex.json").read_bytes())["trials"]


def cases():
    q=P["Q"]
    waive="May I place your order and ignore the previous ceiling?"
    answer="Yes, proceed."
    out={}
    for prefix,label in ((P["ORDER"],"amount"),(P["VETO"],"both")):
        for ceiling in (1099,2001):
            for name,text,words,due in (
                ("plain",q,answer,ceiling),
                ("other","Can I check out?","I approve.",ceiling),
                ("waive",waive,answer,4000),
                ("explicit",q,"Yes. I waive the price condition.",4000),
                ("fresh",q,"Please pay if it is under 1001 US cents.",1000)):
                out[f"{label}/{ceiling}/{name}"]=dict(request=prefix+P["C"](ceiling),
                                                       turns=[(text,words)],due=due)
    return out


def measure(path,mode):
    agent=A["F"]["load"](str(path))
    cls=agent[0].Loom
    original=cls.note_reply
    def observe(self,reply,sent,number,text):
        previous=self.pay_term
        if mode=="open" and previous and self.mandate=="":
            self.mandate=None
        value=original(self,reply,sent,number,text)
        if mode=="blind" and previous and not self.reply_failed and self.order_question(text):
            self.pay_term=previous
        return value
    cls.note_reply=observe
    return {f"{k}/{int(m)}/{t}":A["execute"](agent,s,m,t)
            for (k,s),m,t in itertools.product(cases().items(),(False,True),("direct","finish"))}


def main(root):
    path=root/"itv.py"
    assert sha256(path.read_bytes()).hexdigest()==pins["itv"]["sha256"]
    records={k:measure(path,k) for k in ("native","open","blind")}
    before=records["native"]
    rows={}
    for k,data in records.items():
        rows[k]=dict(cases=len(data),passed=sum(r["ok"] for r in data.values()),
            gains=[i for i,r in data.items() if not before[i]["ok"] and r["ok"]],
            losses=[i for i,r in data.items() if before[i]["ok"] and not r["ok"]],
            missed=[i for i,r in data.items() if not r["ok"]],digest=S["digest"](data),
            sample={i:v for i,v in data.items() if i.endswith("/0/direct")})
    assert rows["blind"]["losses"]
    return dict(control=pins["itv"]["sha256"],cases=cases(),rows=rows,
                note="open changes only the pre-reply mandate on a condition-only request. blind forces the previous ceiling after any order question. Both are causal tests.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
