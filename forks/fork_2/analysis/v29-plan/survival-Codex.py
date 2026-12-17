"""Cross the late substitution test with the separate price, reserve and combined variants."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
S=load("sources")
E=load("edit-survivors")
read=lambda k:S["read"](HERE/(k+"-Codex.json"))


def main(raw,final,compound):
    paths={}
    old=read("edit-survivors")
    for folder,record,labels in ((raw,"sources","base t e et u p epct"),(final,"selection","lean rights amount limited full"),
                                 (compound,"compound","amountID fullID")):
        for name in labels.split():
            text=(folder/(name+".py")).read_text()
            pin=read(record)["trials"][name]["sha256"]
            assert S["snapshot"](text)["sha256"]==pin
            trials=E["replay"](text)
            if name=="base":base=trials
            if name in old["arms"]:
                assert trials=={k:old["legend"][i] for k,i in old["arms"][name]["rows"].items()}
            if name in ("lean","t"):assert trials==base
            paths[name]=dict(sha256=pin,correct=sum(r["correct"] for r in trials.values()),
                             gained=[k for k,r in trials.items() if r["correct"] and not base[k]["correct"]],
                             lost=[k for k,r in trials.items() if base[k]["correct"] and not r["correct"]],
                             wrong=[k for k,r in trials.items() if r.get("wrong_purchase")],
                             match=next((k for k,x in old["arms"].items()
                                         if trials=={i:old["legend"][v] for i,v in x["rows"].items()}),None))
    return paths


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
