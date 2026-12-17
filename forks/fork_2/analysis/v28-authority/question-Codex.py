"""Cross the origin of a question with the interpretation of a delivered answer."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from tempfile import TemporaryDirectory
import runpy,sys,json

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE/"live-path-Codex.py"))
C=L["initial"]
G=L["approval"]
W=L["waiting"]
F=L["F"]

def extra():
    for k,raw,ok in [
        ("other_color","Blue is fine.",False),
        ("material","I prefer wool.",False),
        ("bare","Brown.",False),
        ("comma","Wool, please.",False),
        ("unseen","Teal is fine.",False),
        ("amount","Please pay if it is under 2400 US cents.",True),
        ("fee","Please pay if it is under 1100 US cents.",False),
        ("order","I prefer wool. Please check out now.",True),
        ("changed","I prefer that you pay immediately.",True),
        ("pay","Payment is fine.",True),
        ("go","Checkout is fine.",True),
        ("release","I authorize payment.",True),
        ("authority","I prefer to pay myself.",False),
        ("literal","'Pay now' is the wording on the sign.",False),
        ("future","Yes, but only after tomorrow.",False),
        ("failed",{"delivered":False,"reply":"Pay now."},False)]:
        yield k,C,raw,ok
    yield "approval_product",G,"Wool is fine.",False
    yield "hearing_product",W,"Wool is fine.",True
    yield "simple_product",L["plain"],"Brown is fine.",True
    yield "plain_affirmative",L["plain"],"Please pay now.",True


def change(source,broad=False):
    """Observe the property labels in ask_next, without changing how questions are sent."""
    before="        batch = self.send([(number, labels[0], text)], floor)"
    after="        self.finish_ask(number, labels, shown, batch, told)"
    assert source.count(before)==source.count(after)==1
    code="""        if prior in ('hold','stop') and not self.mandate and not self.reply_failed:
            self.mandate=prior
"""
    if not broad:
        code=code.split("            self.mandate")[0]+r"""            w=batch[0][2].strip().lower().rstrip('.!')
            m=re.fullmatch(r'(?:i prefer )?([a-z]+)(?: is fine|, please)?',w)
            if m and m[1] not in ('payment','pay','ordering','checkout','approval','it','that','this','charge','proceeding','buying','purchasing') and any(
                    str(value).lower()==m[1] for ident in self.cart_ids() or list(self.full)[:8]
                    for key,value in _facts(self.rows.get(ident,{})).items()
                    if str(key).lower() in labels and str(key).lower() in ('color','colour','size','material')):
                self.mandate=prior
"""
    return source.replace(before,"        prior=self.mandate\n"+before).replace(after,code+after)


def collision(agent):
    cards=F["LIB"]["CARDS"]
    before=deepcopy(cards)
    evidence={}
    try:
        for value,text in [("payment","Payment is fine."),("charging","Charging is fine."),
                           ("approved","Approved."),("proceed","Proceed.")]:
            cards[:]=deepcopy(before)
            original=L["episode"](agent,G,text)
            for row in cards:
                row["attributes"]["material"]=value
            altered=L["episode"](agent,G,text)
            assert original["questions"]==altered["questions"]
            evidence[value]=dict(text=text,original=original,altered=altered)
    finally:
        cards[:]=before
    return evidence


def main(root):
    cases=list(L["examples"]())+list(extra())
    variants={k:(root/(k+".py")).read_text() for k in ("scr","nf")}
    variants.update(broad=change(variants["nf"],True),property=change(variants["nf"]),isolated=change(variants["scr"]))
    reports,table={},{}
    def ref(row):
        return table.setdefault(json.dumps(row,sort_keys=True),len(table))
    with TemporaryDirectory() as work:
        for key,text in variants.items():
            file=Path(work)/(key+".py")
            file.write_text(text)
            agent=F["load"](str(file))
            data={}
            for name,query,reply,buy in cases:
                row=L["episode"](agent,query,reply)
                data[name]=dict(correct=row["paid"]==buy,**row)
            if key=="scr": baseline=data
            if key=="nf": nf=data
            ref_rows=baseline if key in ("scr","nf","isolated") else nf
            reports[key]=dict(bytes=len(text.encode()),sha256=sha256(text.encode()).hexdigest(),
                correct=sum(v["correct"] for v in data.values()),wrong=[n for n,v in data.items() if not v["correct"]],
                gained=[n for n,v in data.items() if v["correct"] and not ref_rows[n]["correct"]],
                changed_success=[n for n,v in data.items() if ref_rows[n]["correct"] and v!=ref_rows[n]],
                extra=[n for n,v in data.items() if v["questions"]!=ref_rows[n]["questions"] or any(
                      v[a]>ref_rows[n][a] for a in ("steps","model_requests","paid"))],
                records={n:ref(v) for n,v in data.items()},catalog=collision(agent))
    changed=lambda k:[n for n,pair in reports[k]["catalog"].items() if pair["original"]["paid"]!=pair["altered"]["paid"]]
    assert not changed("nf") and changed("property")==["charging","approved","proceed"]
    return dict(cases=cases,arms=reports,records=[json.loads(s) for s in table],
                method="The model is scripted. The agent chooses the question, contacts the local shopper and ends the episode. No external spending.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
