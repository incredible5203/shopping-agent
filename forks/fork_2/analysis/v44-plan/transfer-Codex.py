"""Recheck isolated questions and catalog facts, never continue a paid model conversation."""
from hashlib import sha256
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import runpy,lzma,json,sys,contextlib,io

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v41-plan"
B=runpy.run_path(str(OLD/"boundaries-Codex.py"))
G=B["S"]
I=runpy.run_path(str(HERE.parent/"v41-build/increment-Codex.py"))
read=lambda p:json.loads(p.read_bytes())
H=lambda r:sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()


def one(path):
    agent=G["F"]["load"](str(path))
    goals={c["task"]:c for c in G["L"]["schedule"]()}
    signals,choices={},{}
    for t in recorded:
        key=t["result"]["task"]
        c=goals[key]
        signals[key]=G["probe"](agent,c,t)
        if c["hidden"] is not None:choices[key]=B["choice"](agent,c)
    assert len(signals)==540 and len(choices)==180
    facts=G["examples"](agent)
    previous=read(OLD/"signals-Codex.json")
    before=read(OLD/"boundaries-Codex.json")["choices"]
    assert signals.keys()==previous["tasks"].keys() and choices.keys()==before.keys()
    def diff(prior,current):
        return {k:x for k,x in current.items() if H(prior[k])!=H(x)}
    return dict(observed=H(signals),differences=diff(previous["tasks"],signals),
                examples=facts,same_examples=previous["examples"]==facts,
                choice_digest=H(choices),choice_changes=diff(before,choices),
                accepted=sum(r["accepted"] for r in choices.values()),count=len(choices),
                recognized=sum(ok for r in signals.values() for _,ok in r["approval"]),
                recognized_total=sum(len(r["approval"]) for r in signals.values()))


def main(root,manifest):
    global recorded
    sources=read(manifest)["trials"]
    raw=(G["Z"]/"evidence.json.xz").read_bytes()
    assert sha256(raw).hexdigest()==read(OLD/"ledger-Codex.json")["evidence"]
    recorded=[t for g in json.loads(lzma.decompress(raw)).values() for t in g["records"] if t["result"]["label"]=="f2v40"]
    paths=[root/(k+".py") for k in ("u43","ncq")]
    for path in paths:assert sha256(path.read_bytes()).hexdigest()==sources[path.stem]["sha256"]
    with ProcessPoolExecutor(2) as pool:
        reports=dict(zip(("u43","ncq"),pool.map(one,paths)))
    # Reuse the unchanged v40 versus v41 runner, replacing only the candidate pin.
    I["PINS"]["rwdpc"]=sources["ncq"]
    output=io.StringIO()
    with contextlib.redirect_stdout(output):I["main"](paths[1])
    baseline=HERE.parent/"v41-build/increment-Codex.json"
    assert output.getvalue().encode()==baseline.read_bytes()
    renewal=runpy.run_path(str(HERE.parent/"v42-build/renewal-Codex.py"))
    renewal["PINS"]["svp"]=sources["ncq"]
    saved=HERE.parent/"v42-build/renewal-Codex.json"
    assert (json.dumps(renewal["main"](paths[1]),sort_keys=True)+"\n").encode()==saved.read_bytes()
    return dict(reports=reports,paid_file=sha256(raw).hexdigest(),increment=sha256(baseline.read_bytes()).hexdigest(),
                renewal=sha256(saved.read_bytes()).hexdigest())


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
