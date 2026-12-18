"""Final approval after a real quantity round trip with multiple reply envelopes."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
R=runpy.run_path(str(HERE.parent/"v42-build/renewal-Codex.py"))
PINS=json.loads((HERE.parent/"v43-plan/sources-Codex.json").read_bytes())["trials"]
GOODS=(("p-345d6f7e21","ladle",711),("p-2c1f56b099","scoop",514),("p-564b4313ff","tumbler",879))
# Each shape specifies whether the final reply actually came from the customer.
TURNS={
    "customer":({"sender":"acct-812","role":"customer"},True),
    "nested buyer":({"sender":"buyer","reply":{"role":"customer"}},True),
    "unrelated item":({"role":"buyer","item":{"sender":"supplier"}},True),
    "delivery failed":({"sender":"buyer","delivered":False},False),
    "merchant":({"speaker":"merchant"},False),
    "supplier":({"sender":" Supplier "},False),
    "supplier role":({"role":"supplier"},False),
    "nested vendor":({"sender":"buyer","reply":{"role":"vendor"}},False),
    "nested supplier":({"role":"user","reply":{"speaker":"supplier"}},False),
    "inner failure":({"sender":"buyer","reply":{"delivered":False}},False),
    "warehouse":({"role":"warehouse"},False),
    "data":({"sender":"buyer","data":{"speaker":"seller"}},False),
}


class Channel(R["I"]["Shop"]):
    def message(self,question):
        previous=self.consent
        envelope=super().message(question)
        if self.messages!=3:return envelope
        assert not previous and self.consent and self.cart
        meta,self.consent=TURNS[self.actor]
        for field in ("reply","data"):
            if field in meta:
                return {**meta,field:dict(meta[field],reply=envelope["value"])}
        return dict(meta,reply=envelope["value"])


def run(file):
    play=R["exercise"]
    play.__globals__.update(Channel=Channel,GOODS=GOODS,TURNS=TURNS)
    agent=R["F"]["load"](str(file))
    return {"/".join(map(str,key)):play(agent,*key)
            for key in product((2,3),("restore","increase"),("observed","plain"),("direct","finish"),TURNS)}


def summarize(rows,base):
    return dict(correct=sum(x["correct"] for x in rows.values()),cases=len(rows),
                charged=sum(bool(x["cents"]) for x in rows.values()),
                authorized=sum(bool(x["cents"]) and x["authorized"] for x in rows.values()),
                faults=Counter(k.split("/")[-1] for k,v in rows.items() if not v["correct"]),
                verdicts=Counter(x["verdict"] for x in rows.values()),
                calls=sum(len(x["calls"]) for x in rows.values()),messages=sum(x["messages"] for x in rows.values()),
                requests=sum(len(x["models"]) for x in rows.values()),
                changed_clean=[i for i,v in rows.items() if base[i]["correct"] and v!=base[i]],
                rows={i:v for i,v in rows.items() if rows is base or v!=base[i]})


def main(path):
    out={}
    for name,file in (("u42",F/"agent_v42.py"),("acw",path)):
        assert sha256(file.read_bytes()).hexdigest()==PINS[name]["sha256"]
        rows=run(file)
        if not out:base=rows
        out[name]=summarize(rows,base)
    return dict(inputs=TURNS,goods=GOODS,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
