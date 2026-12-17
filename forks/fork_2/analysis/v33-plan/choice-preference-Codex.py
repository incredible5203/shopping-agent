"""Repeat all choice scripts on the four extended arms or on both revised proposals."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "choice-store-Codex.py"))
R = S["R"]
P = runpy.run_path(str(HERE / "cart-Codex.py"))["preference"]


def main(revised=False):
    read = R["read"]
    earlier = read(HERE / "choice-replay-Codex.json")
    store = read(HERE / "choice-store-Codex.json")
    S["verify"](store)
    assert store["inputs"] == S["specs"]()
    pins = read(HERE / ("revised-Codex.json" if revised else "extended-Codex.json"))["trials"]
    variants = R["variants"]([])
    if revised:
        ops = runpy.run_path(str(HERE / "revision-Codex.py"))["OPS"]
        def transformed(arm):
            source = variants["base"]
            for key in arm:
                source = ops[key](source)
            return source
        jobs = [(arm, "o", transformed(arm)) for arm in ("rop", "reop")]
    else:
        jobs = [("p" if k == "base" else k + "p", k, P(variants[k])) for k in ("base", "c", "o", "co")]
    reports = {}
    with TemporaryDirectory() as work:
        for arm, prior, source in jobs:
            raw = source.encode()
            assert sha256(raw).hexdigest() == pins[arm]["sha256"]
            assert len(raw) == pins[arm]["bytes"] < 900000
            path = Path(work) / (arm + ".py")
            path.write_bytes(raw)
            agent = S["F"]["load"](str(path))
            groups = R["exercise"](agent)
            counts = {}
            for family, rows in groups.items():
                reference = earlier[prior]["groups"][family]
                assert sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest() == reference["digest"]
                counts[family] = len(rows)
            fresh = {key + "/" + route:S["test"](agent, case, route)
                     for key,case in store["inputs"].items() for route in ("direct","finish")}
            assert json.loads(json.dumps(fresh)) == {k:store["records"][ref] for k,ref in store["arms"][prior]["rows"].items()}
            counts["fresh_including_ambiguous"] = len(fresh)
            reports[arm] = dict(prior=prior, **pins[arm], identical=counts)
    return reports


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    if sys.argv[1:] not in ([], ["--revised"]):
        raise SystemExit("Expected an optional --revised flag")
    print(json.dumps(main(bool(sys.argv[1:])), indent=1))
