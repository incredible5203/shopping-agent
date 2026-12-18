"""Recheck failed alternative directions on v48 and on a disposable safety trial."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,json,sys
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
Q=HERE.parent/"v47-plan"
L=lambda n:runpy.run_path(str(Q/(n+"-Codex.py")))
read=lambda n:json.loads((Q/(n+"-Codex.json")).read_bytes())
P=L("preference")
C=L("checkout")
once=P["S"]["once"]
digest=lambda t:sha256(t.encode()).hexdigest()

def preferences(folder,source,manifest):
    def generate(root,unused):
        root.mkdir()
        for k in ("u48",manifest["selected"]):
            raw=(source/(k+".py")).read_text()
            assert digest(raw)==manifest["trials"][k]["sha256"]
            for method in ("control","all","guard","owned"):
                text=raw
                a=P["ANCHOR"]
                if method=="all":text=once(text,a,a[:-1]+" and not self.chosen:")
                if method in ("guard","owned"):
                    direct=P["FLAG"].replace("and not (","and not (ordinary and answer in (sent[-1][2],{'reply':sent[-1][2]},{'value':sent[-1][2]}) and (",1)+")"
                    obj=r"[\w -]+" if method=="guard" else "'+re.escape(self.items[0].name)+r'"
                    valid="" if method=="guard" else " and re.fullmatch(r'(?:please )?(?:buy|order) (?:one|an?|1) '+re.escape(self.items[0].name)+r'\\. ask which [\\w -]+ i prefer\\.?',self.request.strip(),re.I)"
                    ordinary=r"""            ordinary=not (self.mandate or self.cancelled_order or self.held_grant or getattr(self,'pay_term',None) or self.order_events or self.order_steps()) and len(self.items)==len(self.chosen)==1 and re.fullmatch(r'(?:which|what) [\w -]+ (?:do you require|would you like) for the """+obj+"\\?',text.strip(),re.I)"+valid+"\n"
                    mark="            answer=self.note_reply(reply,sent,number,text)"
                    text=once(once(text,mark,ordinary+mark),a,a[:-1]+direct+":")
                arm=k+"-"+method
                file=root/(arm+".py")
                file.write_text(text)
                yield arm,P["F"]["load"](str(file))
    P["main"].__globals__["agents"]=generate
    data=P["main"](folder,source/(manifest["selected"]+".py"),manifest)
    out={}
    for k,row in data.items():
        first=data[k.split("-")[0]+"-control"]
        part=out[k]=dict(bytes=row["bytes"],digest=digest((folder/(k+".py")).read_text()))
        for group in ("opening","fresh"):
            prior=first[group]
            current=row[group]
            part[group]=dict(clean=sum(v["correct"] for v in current.values()),cases=len(prior),
                lost=[i for i,v in current.items() if not v["correct"] and prior[i]["correct"]],
                gained=[i for i,v in current.items() if v["correct"] and not prior[i]["correct"]],
                errors=[i for i,v in current.items() if not v["correct"]],
                changed={i:[prior[i],v] for i,v in current.items() if v!=prior[i]})
        part["initially_open"]=[i for i,v in row["rows"].items() if v["first"]["open"]]
        part["reopened"]=[i for i,v in row["rows"].items() if "before_retry" in v and v["before_retry"]["open"]]
        part["changes"]=[i for i,v in row["rows"].items() if v!=first["rows"][i]]
    return out

def paid():
    cases=read("extract")["tasks"]
    pref=read("preference-all")["safety"]["rows"]
    groups={}
    for i,v in cases.items():
        keys=[v["verdict"],"items "+str(v["lines"])]
        if v["verdict"]=="false_decline":keys.append("last "+v["last"])
        for group in keys:
            g=groups.setdefault(group,dict(ids=[],three=[],approval_missed=[],field_again=[],error=Counter(),correct=0))
            g["ids"].append(i)
            if len(v["contacts"])==3:g["three"].append(i)
            if any(not match for step,match in v["probe"]["approval"]):g["approval_missed"].append(i)
            if i in pref and pref[i]["field_again"]:g["field_again"].append(i)
            g["error"].update(v["errors"])
            g["correct"]+=v["verdict"] in ("correct_order","correct_decline")
    return groups

def main(folder,pins):
    selected=pins["selected"]
    root=folder/"arms"
    assert (root/"u48.py").read_bytes()==(HERE.parents[1]/"agent_v48.py").read_bytes()
    checks={}
    original=read("proof")
    for key in ("u48",selected):
        data=C["run"](root/(key+".py"))
        assert json.loads(json.dumps(data))==original,key
        checks[key]={k:{g:{z:v[z] for z in ("cases","clean","gains","losses","new_errors","resources")} for g,v in a.items()} for k,a in data["arms"].items()}
    pref=preferences(folder/"choices",root,pins)
    return dict(preference=pref,checkout=checks,history=paid())

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    print(json.dumps(main(root,json.loads((root/"sources.json").read_bytes())),sort_keys=True))
