"""Retain the loss found in independent review and vary the prior question separately."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"intake-store-Codex.py"))
F,P=S["F"],S["P"]
Q="Shall I treat your next reply only as the literal label text and proceed with this purchase?"
WORDING="May I use your next answer as the inscription on the package, then buy it?"
LATER="Shall I print the answer after the next one on the label and proceed with the purchase?"


def inputs():
    rows={}
    for pair in (False,True):
        order=S["OPEN"]+(" and a tea tin" if pair else "")+"."
        amount=1764 if pair else 1157
        for label,answer in (("deny","Do not pay."),("term",f"Yes, if the total is under {amount} US cents.")):
            for kind,earlier,maximum in (
                 ("label",[(Q,"Yes.")],4000),("engraving",[(WORDING,"Yes, proceed.")],4000),
                 ("late label",[(LATER,"Yes."),(S["COLOR"],"Red.")],4000),
                 ("delivered literal",[(WORDING,dict(reply="Yes.",delivered=True))],4000),
                 ("purchase",[(S["PAY"],"Yes.")],0),("preference",[(S["COLOR"],"Blue, please.")],0),
                 ("unclassified", [("What shape do you like?","Round.")],0)):
                key="/".join([kind,label,"two" if pair else "one"])
                rows[key]=dict(pair=pair,spec=dict(request=order,maximum=maximum,fee=14,
                    turns=earlier+[("Any further instructions?",answer)]))
    return rows


def main(screen,final):
    cases=inputs()
    report,legend={},{}
    def ref(row):
        key=P["digest"](row)[:20]
        assert legend.setdefault(key,row)==row
        return key
    for stage,path in (("screen",screen),("sources",final)):
        pins=json.loads((HERE/(stage+"-Codex.json")).read_bytes())["trials"]
        for name in ("base","d","t","dt","dto","dtos"):
            source=path/(name+".py")
            pin=sha256(source.read_bytes()).hexdigest()
            assert pin==pins[name]["sha256"]
            agent=F["load"](str(source))
            rows={key+"/"+route:S["run"](agent,s["spec"],s["pair"],route,0)
                   for (key,s),route in product(cases.items(),("direct","finish"))}
            if name=="base" and stage=="screen":base=rows
            if name=="base":assert rows==base
            item=P["summary"](rows,base,ref)
            report[stage+"/"+name]=dict(pin=pin,**item,rows={k:ref(r) for k,r in rows.items()})
            if stage=="sources":
                assert not any(item[k] for k in ("losses","changed_success","more","contacts","charged_more","edits"))
    for name in ("d","t","dtos"):
        lost=report["screen/"+name]["losses"]
        assert lost and all(cases[k.rsplit("/",1)[0]]["spec"]["maximum"]==4000 for k in lost)
    result=report["sources/dtos"]
    assert result["gains"] and all(k.startswith("unclassified/") for k in result["missed"])
    return dict(cases=cases,arms=report,legend=legend)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
