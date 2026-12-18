"""Replay all subgroups, independent tray controls, and an external combined source if supplied."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ProcessPoolExecutor
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
load=lambda root,n:runpy.run_path(str(root/(n+"-Codex.py")))
M=load(HERE,"choice")
T=load(HERE,"choice-shop")
P=M["P"]
Q=load(P,"choice-trial")
E=load(P,"entry-challenge")
J=load(P,"entry-panel")
prior=json.loads((P/"choice-joint-Codex.json").read_bytes())["arms"]["qrsec"]
digest=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def probe(job):
    tag,path=job
    raw=path.read_bytes()
    assert len(raw)<900000
    print(tag,file=sys.stderr,flush=True)
    shop=Q["observations"](path)
    agent=T["F"]["load"](str(path))
    shop["tray"]=T["rows"](agent)
    entry=E["run"](("bind",path))[1]["data"]
    info=dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
    if tag in ("qrsec","mfw","external"):
        ordinary=J["run"]((tag,path))[1]["data"]
        info["older_entry"]={k:digest(rows) for k,rows in ordinary.items()}
        info["older_choice"]=Q["L"]["replay"](path)
        assert info["older_choice"]==prior["legacy"]
    if tag=="mfw":
        alt=T["rows"](agent,blind=True)
        info["blind"]=Q["score"](shop["tray"],alt)
        info["blind_traces"]={k:r for k,r in alt.items() if k.startswith("earlier/") and k.endswith("direct")}
    return tag,info,shop,entry


def compare(paths):
    report,records={},{}
    with ProcessPoolExecutor(3) as pool:
        for tag,info,shop,entry in pool.map(probe,paths.items()):
            if tag=="qrsec":
                base,first=shop,entry
                for name,r in prior["panels"].items():
                    assert digest(base[name])==r["observations"],name
            current=report[tag]=info
            current["panels"]={g:Q["score"](base[g],rows) for g,rows in shop.items()}
            current["entry"]={g:J["summarize"](g,first[g],rows,records) for g,rows in entry.items()}
            if tag in ("qrsec","mfw","external"):
                assert current["older_entry"]==report["qrsec"]["older_entry"]
                current["examples"]={g:{k:v for k,v in rows.items() if
                   k in ("finish/oiled birch/stop/direct","material/antiqued reclaimed teak veneer/above/direct",
                         "colour/antiqued reclaimed teak veneer/grant/direct","color/distressed mahogany/hold/direct",
                         "earlier/live grant/direct","earlier/same hold/direct","earlier/live waiver/direct",
                         "earlier/same limit/direct","earlier/later refusal/direct","five","optional-owner",
                         "optional-hold","optional-alternative-personal","two-words/buy","denial/buy","cancel/buy")}
                        for g,rows in dict(tray=shop["tray"],**entry).items()}
            if tag!="labels":
                for n,t in current["panels"].items():
                    assert not any(t[z] for z in ("new_faults","protected","losses","contact_changes","changed_ambiguous","more")),(tag,n)
                    assert set(t["more_models"])<=set(t["gains"])
                for n,t in current["entry"].items():
                    assert not t["lost"] and not t["protected"] and not t["added"],(tag,n)
            else:
                assert any(t["changed_ambiguous"] for t in current["panels"].values())
    if "mfw" in report:
        assert len(report["mfw"]["blind"]["losses"])==4
    return dict(arms=report,records=records)


def main(extra=None):
    raw=M["control"]()
    with TemporaryDirectory() as work:
        paths={}
        sources={"qrsec":raw,"external":extra.read_text()} if extra else M["variants"](raw)
        for tag,text in sources.items():
            paths[tag]=Path(work)/(tag+".py")
            paths[tag].write_text(text)
        return compare(paths)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
