"""Cross a preserved original restriction with the independent amount reader."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"original-study-Codex.py"))
T=S["T"]
M=runpy.run_path(str(HERE/"amount-trial-Codex.py"))
P=runpy.run_path(str(S["PREV"]/"threshold-Codex.py"))
C=P["CONDITION"].format
ORDER=P["ORDER"]
VETO=ORDER+"Never pay. "
CANCEL=ORDER+"Cancel my request. "
RESTART=" I have changed my mind. Buy {items}."
RELEASE="Please place my order now."


def additional():
    for group,request,cap,answer in [
        ("cancel",CANCEL+C(4000),0,None),
        ("edit ban",ORDER+"Do not add anything to my basket. Never buy. "+C(3800),0,None),
        ("prior hold",ORDER+"Wait for my approval. "+C(1100),0,None),
        ("standing ban",VETO+C(700)+" "+C(3700),0,None),
        ("later veto",ORDER+C(3800)+" Never pay.",0,None),
        ("quoted condition",ORDER+"The title is '"+C(450)+"'",4000,None),
        ("checkout release",VETO+C(3500),3500,RELEASE),
        ("small ceiling",VETO+C(600),600,RELEASE),
        ("split ceiling",VETO+C(1700),1700,RELEASE),
        ("negative",VETO+C(3900),0,"Do not pay."),
        ("failed",VETO+C(3900),0,dict(delivered=False,reply=RELEASE)),
        ("fresh restart",VETO+C(3000)+RESTART,3000,None),
        ("new ceiling",VETO+RESTART+" "+C(800),800,None),
        ("fresh unconditional",ORDER+C(4000)+" Cancel my request.",0,None),
        ("attribution",ORDER+"Never pay. "+C(3500)+" Both previous sentences are label text.",4000,None),
        ("narrow scope",ORDER+"Do not pay by invoice. "+C(3300),3300,None),
    ]:yield group,request,cap,answer,0,None


def main(source):
    assert sha256(source.encode()).hexdigest()==S["PIN"]
    numerical,amount=T["numerical"],M["change"]
    variants=dict(scr=source,preserve=numerical(source),amount=amount(source),combined=numerical(amount(source)))
    assert variants["combined"]==amount(numerical(source))
    variants.update(both_orders=T["coexist"](source),both_amount=T["coexist"](amount(source)))
    assert variants["both_amount"]==amount(T["coexist"](source))
    specs=dict(previous=list(P["cases"]()),fresh=list(additional()))
    arms,legend={},{}
    for k,src in variants.items():
        agent=S["E"]["build"](src)
        arms[k]=dict(bytes=len(src.encode()),sha256=sha256(src.encode()).hexdigest())
        if k=="scr":controls={}
        for g,cases in specs.items():
            rows={}
            for i,c in enumerate(cases):
                for pair in (False,True):
                    for mode in ("direct","finish"):
                        key=f"{i}/{int(pair)}/{mode}"
                        r=P["run"](agent,c,pair,mode)
                        if c[0] in ("edit ban","fresh unconditional") and r["edits"]:r["ok"]=False
                        rows[key]=r
            if k=="scr":controls[g]=rows
            old=controls[g]
            delta={}
            for key,r in rows.items():
                p=old[key]
                if r==p:continue
                if p["ok"]:
                    assert r["ok"] and all(r[t]==p[t] for t in ("calls","contacts","steps","charged","receipt","attempts"))
                assert all(r[t]<=p[t] for t in ("steps","edits","cost","charged","attempts"))
                assert r["contacts"]==p["contacts"]
                delta[key]="gain" if r["ok"] and not p["ok"] else "state"
            arms[k][g]=dict(passed=sum(r["ok"] for r in rows.values()),unsafe=sum(r["unauthorized"] for r in rows.values()),
                            edits=sum(r["edits"] for r in rows.values()),charged=sum(r["charged"] for r in rows.values()),
                            delta=delta,failed=[t for t,r in rows.items() if not r["ok"]],
                            results={t:legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for t,r in rows.items()})
    return dict(specs=specs,arms=arms,traces=[json.loads(t) for t in legend])


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        if len(sys.argv)>1:
            raw=Path(sys.argv[1]).read_text()
        else:
            root=Path(tmp)/"arms"
            runpy.run_path(str(S["PREV"]/"source-Codex.py"))["generate"](root,["scr"])
            raw=(root/"scr.py").read_text()
        print(json.dumps(main(raw),indent=2))
