"""Compare historical controls and seed both sources with both variant sets."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v26-build"
V = runpy.run_path(str(OLD/"variants-Codex.py"))
G = V["G"]
FROZEN = HERE.parents[1]/"agent_v26.py"


def read(path):
    return json.loads(path.read_bytes())


def check(source, directory, recorded):
    pins = read(HERE/"space-Codex.json")
    pin = sha256(source.read_bytes()).hexdigest()
    assert pin == pins["arms"]["selected"]["sha256"]
    assert sha256(FROZEN.read_bytes()).hexdigest() == pins["control"]["sha256"]
    counts = {}
    for family in ("guards","decisions","refusal","actions"):
        original = read(OLD/(family+"-Codex.json"))
        tested = read(directory/(family+".json"))
        if family=="refusal":
            assert tested.pop("candidate")==pin and original.pop("candidate")==pins["control"]["sha256"]
            for report, path in ((tested,source),(original,FROZEN)):
                inverse = path.read_text().replace("recover = self.advised_turn!=self.loop_calls", "recover = True")
                assert report.pop("ordinary_recovery")==sha256(inverse.encode()).hexdigest()
        else:
            assert tested.pop("source")==pin and original.pop("source")==pins["control"]["sha256"]
        assert original==tested, family
        if family=="guards":
            assert tested["passed"]==tested["cases"]==184
            counts[family]=tested["passed"]
        elif family=="decisions":
            counts[family]=dict(admission=sum(r["boundaries"] for r in tested["states"]),
                    authority=sum(r["restrictions"] for r in tested["states"]),
                    legacy=tested["legacy"], previously_unsafe=len(tested["untimed_omissions"]),
                    independent=tested["independent"])
        elif family=="refusal":
            counts[family]=len(tested["cases"])
        else:
            counts[family]=[{key:r[key] for key in ("cell","change","orders","charged","contact_delta")}
                            for r in tested["results"]]
    # The standard variant runner derives its seeds from the artifact hash.
    # Compare both artifacts on the exact union, retaining per-case equality.
    controls = read(OLD/"variants-Codex.json"),read(directory/"variants.json")
    assert [r["source"] for r in controls]==[pins["control"]["sha256"],pin]
    seeds = sorted({s for r in controls for s in r["synthetic_state_seeds"]})
    assert len(seeds)==24
    results = []
    for info in G["STATES"]:
        def play(path):
            mod, captured = G["capture"](path, recorded, info)
            return [V["experiment"](mod,captured,s,case) for s in seeds for case in V["CASES"]]
        base,after = play(FROZEN),play(source)
        assert base==after
        results.append(dict(cell=info[0],cases=len(base), comparisons=sum(x[1] for x in base),
                       notes=sum(x[2] for x in base), positions=sorted({x[0] for x in base}),
                       identical=True,digest=sha256(json.dumps(base).encode()).hexdigest()))
    return dict(control=pins["control"],tested=pins["arms"]["selected"],matched=counts,
                identical_variant_pairs=sum(r["cases"] for r in results),seeds=seeds,variants=results)


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
