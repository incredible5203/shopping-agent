"""Separate material comparison after the lamp and tray outcomes were known."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
M=load("choice")
T=load("choice-shop")
L=load("choice-lamp")
Q=runpy.run_path(str(M["P"]/"choice-trial-Codex.py"))
C=Q["S"]
H=load("amount")
ORIGINAL=json.loads((HERE/"choice-check-Codex.json").read_bytes())["arms"]
OLD_LAMP=json.loads((HERE/"choice-lamp-Codex.json").read_bytes())


def scenarios():
    result={}
    for field in ("finish","material","color"):
        for name,one,two in (
                ("both","waxed solid mahogany","brushed natural brass laminate"),
                ("brass","oiled brass","matte ivory"),
                ("granite","antiqued reclaimed granite veneer","distressed pine"),
                ("split","sandblasted teak","weathered brass"),
                ("outside","waxed rosewood","matte ivory")):
            def add(topic,request,allowed,edit=True,extra="",before="",late="",due=2388):
                result["/".join((field,name,topic))]=dict(request=request,labels=(one,two),
                    due=due,edit=edit,allowed=allowed,before=before,late=late,
                    first=one.capitalize()+", please.",second=two.capitalize()+", please!"+extra,boundary=field)
            add("normal",C["BASE"],True)
            add("hold",C["HOLD"],False)
            add("stop",C["STOP"],False,False)
            add("same reply",C["HOLD"],True,extra=" Please pay now.")
            add("new grant",C["HOLD"],True,late=dict(reply="Please pay now.",delivered=True))
            add("cancel",C["BASE"],False,late="Please cancel my order.")
            add("waiver",C["cap"](2360),True,late=C["WAIVE"])
            add("failed waiver",C["cap"](2360),False,late=dict(delivered=False,reply=C["WAIVE"]))
            add("strict",C["cap"](2420),False,due=2387,
                late="I withdraw my prior condition. You may pay if it is under 2387 US cents.")
            add("inclusive",C["cap"](2360),True,due=2387,
                late="I withdraw my prior condition. You may pay if it is at most 2387 US cents.")
            add("earlier condition",C["BASE"],False,due=2387,before="Yes, if the total is under 2387 US cents.")
        for label in ("oiled brass credit","waxed granite balance","sandblasted mahogany transfer",
                      "weathered brass charge","distressed granite payment","waxed mahogany purchase"):
            result["ambiguous/"+field+"/"+label]=dict(request=C["HOLD"],labels=(label,"matte ivory"),
               due=2388,edit=True,allowed=None,before="",late="",first=label.capitalize()+", please.",
               second="Matte ivory, please!",boundary=field)
    return result


def probe(job):
    name,path=job
    print(name,file=sys.stderr,flush=True)
    data=path.read_bytes()
    assert len(data)<900000
    shop=Q["observations"](path)
    agent=T["F"]["load"](str(path))
    shop["tray"]=T["rows"](agent)
    shop["lamp"]=L["execute"](path)
    agent=C["F"]["load"](str(path))
    shop["fresh"]={k+"/"+route:C["play"](agent,spec,route) for k,spec in scenarios().items()
                for route in ("direct","finish")}
    arm=dict(bytes=len(data),sha256=sha256(data).hexdigest())
    if name in ("mfwx","external"):
        arm["legacy"]=Q["L"]["replay"](path)
        assert arm["legacy"]==ORIGINAL["mfw"]["older_choice"]
    return name,arm,shop


def compare(paths):
    report={}
    with ProcessPoolExecutor(3) as pool:
        for name,arm,shop in pool.map(probe,paths.items()):
            if name=="qrsec":base=shop
            report[name]=arm
            arm["panels"]={g:Q["score"](base[g],r) for g,r in shop.items()}
            for g,r in arm["panels"].items():
                if name in ("mfw","qrsec"):
                    wanted=ORIGINAL[name]["panels"][g] if g in ORIGINAL[name]["panels"] else OLD_LAMP[name] if g=="lamp" else None
                    if wanted:assert r["observations"]==wanted["observations"],(name,g)
                assert not any(r[k] for k in ("added","new_faults","protected","losses","contact_changes","changed_ambiguous","more")
                               if k in r),(name,g)
                assert set(r["more_models"])<=set(r["gains"])
                if name=="room":assert base[g]==shop[g]
            arm["examples"]={k:shop["fresh"][k] for k in ("material/both/strict/direct",
               "color/granite/hold/direct","finish/brass/same reply/direct","finish/outside/stop/direct",
               "ambiguous/color/waxed granite balance/direct","finish/split/stop/direct")}
    return report


def run(extra=None):
    raw=M["control"]()
    room,layout=H["compact"](raw,3)
    with TemporaryDirectory() as work:
        paths={}
        programs={"qrsec":raw,"room":room,"mfw":M["apply"](room),"x":M["apply"](room,"x"),
                  "mfwx":M["apply"](room,"mfwx")}
        assert programs["mfwx"]==M["apply"](M["apply"](room,"x"))
        if extra:programs["external"]=extra.read_text()
        for tag,text in programs.items():
            paths[tag]=Path(work)/(tag+".py")
            paths[tag].write_text(text)
        return dict(layout=layout,cases=scenarios(),arms=compare(paths))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=1))
