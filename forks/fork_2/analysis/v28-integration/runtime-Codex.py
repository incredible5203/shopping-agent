"""Check grouped defaults under interruption, then sample the actual checkout routes."""
from pathlib import Path
from statistics import median
from hashlib import sha256
from tempfile import TemporaryDirectory
import json, runpy, sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-followup"
load=lambda k:runpy.run_path(str(OLD/(k+"-Codex.py")))
read=lambda p:json.loads(p.read_bytes())
R,L=load("reserve-check"),load("loop")


def main(root):
    pins=read(HERE/"source-Codex.json")["trials"]
    roles=("base","lean","odank","compact","combined")
    paths={k:root/(k+".py") for k in roles}
    for k,path in paths.items():
        assert sha256(path.read_bytes()).hexdigest()==pins[k]["sha256"]
    text=paths["combined"].read_text()
    anchor="self.list_last, self.list_wide, self.list_short = 3, 4, 3"
    assert text.count(anchor)==1
    with TemporaryDirectory() as work:
        swapped=Path(work)/"swapped.py"
        swapped.write_text(text.replace(anchor,anchor[:-7]+"4, 3, 3"))
        limits=R["check_runtime"]([paths["base"],paths["combined"],swapped])
    expected=read(OLD/"reserve-Codex.json")["runtime"]
    elapsed=limits.pop("timing")
    expected.pop("timing")
    assert limits==expected
    agents={k:L["F"]["load"](str(p)) for k,p in paths.items()}
    groups={}
    for group in ("preserved","initial","dialogue"):
        reference={k:L["batch"](a,group)[1] for k,a in agents.items()}
        assert reference["base"]==reference["lean"]
        assert reference["odank"]==reference["compact"]==reference["combined"]
        if group=="preserved":
            assert reference["base"]==reference["combined"]
        samples={k:[] for k in roles}
        for i in range(2*len(roles)):
            offset=i%len(roles)
            order=roles[offset:]+roles[:offset]
            for k in order if i<len(roles) else reversed(order):
                timing,actions=L["batch"](agents[k],group)
                assert actions==reference[k]
                samples[k].append(timing["cpu_ms"])
        groups[group]={k:dict(median_cpu_ms=median(v),samples=v,
                              steps=reference[k]["steps"],purchases=reference[k]["purchases"],
                              edits=reference[k]["edits"]) for k,v in samples.items()}
    return dict(pins={k:pins[k]["sha256"] for k in roles},limits=limits,
                constructor_median_ns=elapsed["median"],groups=groups,
                unit="Process CPU milliseconds per batch of 12 offline episodes. Timings depend on the machine.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
