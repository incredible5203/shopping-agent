"""Vary one model reading while preserving the original request, tool proposals and ground truth."""
from collections import Counter
from pathlib import Path
from itertools import product
import runpy,sys,json

P=Path("forks/fork_2/analysis/v56-plan")
load=lambda k:runpy.run_path(str(P/(k+"-Codex.py")))
M=load("brief")
A=load("align")
I=M["I"]


def run(root,arm,correction):
    pair=I["X"]["F"]["load"](str(root/"arms"/(arm+".py")))
    ctx=I["play"].__globals__
    ctx["TERMS"].update(arrange=("I will arrange my own payment.",True,False),
                        combination=("Keep the cart unchanged. I’ll arrange my own payment.",False,False))
    rows={}
    for w,c,f,mode in product(I["WORLDS"],("normal","both","defer","label","arrange","combination"),
                                ("empty","full"),("original","qty","noun","line","spare","budget")):
        if mode=="line" and len(I["WORLDS"][w][1])<2:continue
        row=M["probe"](pair,w,c,f,mode,A["repair"] if correction else None)
        rows[f"{w}/{c}/{f}/{mode}"]=row
    return rows


def main(root):
    original=json.loads((P/"brief-Codex.json").read_bytes())["u55"]["rows"]
    out={}
    for arm,fix in product(("u56","kp"),(False,True)):
        rows=run(root,arm,fix)
        label=arm+("-count" if fix else "")
        if label=="u56":base=rows
        if not fix:assert {k:rows[k] for k in original}==original
        summary={}
        for k,r in rows.items():
            prior=base[k]
            for group in ("total",k.split("/")[1],k.split("/")[-1]):
                stat=summary.setdefault(group,Counter())
                stat.update(r["errors"])
                stat.update(cases=1,ok=not r["errors"],gain=bool(prior["errors"] and not r["errors"]),
                     loss=bool(not prior["errors"] and r["errors"]),new=bool(set(r["errors"])-set(prior["errors"])),
                     extra=len(r["calls"])>len(prior["calls"]) or len(r["models"])>len(prior["models"]))
        out[label]=dict(summary=summary,rows={k:v for k,v in rows.items() if label=="u56" or v!=base[k]})
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
