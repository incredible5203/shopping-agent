"""Intervene on one choice exchange only. Never reuse a grant from another turn."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/"joint-Codex.py"))
C=runpy.run_path(str(HERE/"choice-Codex.py"))


def inject(text,wide):
    def edit(part):
        prior="                batch = self.send([(n,key,text)],self.tail()-1)"
        anchor="                need = key + ': ' + hits[0]"
        extra="" if wide else """ and re.fullmatch(re.escape(hits[0])+r'(?:,? please)?[.! ]*',answer.strip(),re.I)"""
        part=C["once"](part,prior,"                before_offer = self.mandate\n"+prior)
        return C["once"](part,anchor,"                if not earlier and before_offer in ('hold','stop')"+extra+":\n                    self.mandate = before_offer\n"+anchor)
    return C["offer"](text,edit)


def measure(text):
    agent=J["G"]["BUILD"](text)
    rows={f"{k}/{mode}/{route}":J["run"](agent,J["SPEC"][k],mode,route=="direct")
          for k,mode,route in product(J["SPEC"],("first","last","absent"),("direct","finish"))}
    for phrase,grant in (("Blue, please.",False),("Blue please. You may pay now.",True),
                         ("Blue. I would like to pay myself.",False),("I prefer blue.",False)):
        for request,direct in product((J["PREP"],J["PAUSE"]),(False,True)):
            ep,shop=J["D"]["setup"](agent,request,[J["D"]["SHELF"]],[phrase],limit=1,steps=24)
            ep.run_cart(J["TARGET"].copy(),[],1)
            if direct:ep.act(ep.role("buy"),{})
            if not ep.finished:ep.finish()
            status,receipt=shop.ended
            assert status in ("bought","declined") and ep.finished and not ep.cost
            assert ep.step==len(shop.calls)<=24 and ep.msg_used==len(shop.messages)==1
            paid=shop.cart_state()["total"] if status=="bought" else 0
            ok=shop.cart==J["TARGET"] and (paid==1500 and receipt==J["TARGET"] if grant else
                 status=="declined" and not receipt and not any(s.startswith("checkout") for s in shop.calls))
            rows[f"mixed/{phrase}/{request}/{int(direct)}"]=dict(correct=ok,charged=paid,calls=shop.calls,
                cart=shop.cart,authorized=grant,status=status,receipt=receipt,steps=ep.step,contacts=ep.msg_used)
    return rows


def main(root,pins):
    trials=json.loads(pins.read_bytes())["trials"]
    out,legend={},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert legend.setdefault(key,row)==row
        return key
    for v in ("base","a","c","ac"):
        raw=(root/(v+".py")).read_text()
        assert sha256(raw.encode()).hexdigest()==trials[v]["sha256"]
        for mode in ("original","exact","any"):
            text=raw if mode=="original" else inject(raw,mode=="any")
            rows=measure(text)
            if not out:baseline=rows
            def diff(fn):return [k for k,r in rows.items() if fn(baseline[k],r)]
            out[v+"/"+mode]=dict(pin=sha256(text.encode()).hexdigest(),cases=len(rows),
                passed=sum(r["correct"] for r in rows.values()),
                lost=diff(lambda b,r:b["correct"] and not r["correct"]),
                gained=diff(lambda b,r:not b["correct"] and r["correct"]),
                more=diff(lambda b,r:b["steps"]<r["steps"] or b["contacts"]<r["contacts"]),
                unsafe=diff(lambda b,r:not r["authorized"] and r["charged"]),
                rows={k:ref(r) for k,r in rows.items()})
    return dict(arms=out,legend=legend)


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
