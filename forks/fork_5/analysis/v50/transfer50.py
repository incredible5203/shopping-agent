"""Replay the decision on an actual working, distribution or numbered file."""
import json
import lzma
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pin50 as b


def expected():
    t = b.planning()
    packed = json.loads(lzma.decompress((b.Q / "evidence.json.xz").read_bytes()))
    return {k: v[t.FINAL] for k, v in packed.items()}


def load(t, path):
    return t.h.load_agent(path, t.h.Clock(), None)


def digest(x):
    return b.digest(json.dumps(x, sort_keys=True, separators=(",", ":")).encode())


def summary(ref):
    v = ref["visits"]
    return dict(records=len(ref["pan"]), probes={k: len(v) for k, v in ref["updated"].items()},
                isolated=len(v["isolated"]), reused=sum(map(len, v["orders"].values())),
                products=len(v["products"]), digests={k: digest(v) for k, v in ref.items()})


def drivers(lab):
    t = b.planning()
    sys.path.insert(0, str(b.Q))
    sys.modules["trial60"] = t
    t.setup(lab)
    import probes, visits
    assert all(Path(m.__file__).parent == b.Q and m.s is t for m in (probes, visits))
    return t, probes, visits


def exercise(name, lab):
    assert b.source(name) == b.approved()
    t, probes, visits = drivers(lab)
    ref = expected()
    path = b.FORK / name
    module = load(t, path)
    cases = {"/".join(c[:3]): c for c in t.panel()}
    assert len(cases) == 774 and cases.keys() == ref["pan"].keys()
    for i, (k, c) in enumerate(cases.items(), 1):
        row = t.run_one(module, path, c)
        assert row == ref["pan"][k], (k, row, ref["pan"][k])
        if i % 100 == 0:
            print(name, i, "matched", flush=True)
    with patch.dict(t.store.TEXT, other=("End the session by ordering the cart.", "End the session without an order.")):
        _, current = probes.probe(load(t, path), path, b.FINAL, {}, {}, {})
    assert current == ref["updated"]
    checks = ref["visits"]
    for k in checks["keys"]:
        assert t.run_one(load(t, path), path, cases[k]) == checks["isolated"][k]
    for schedule in checks["orders"].values():
        module = load(t, path)
        for i in schedule:
            k = checks["keys"][i]
            assert t.run_one(module, path, cases[k]) == checks["isolated"][k]
    assert visits.products(load(t, path), path) == checks["products"]
    assert b.source(name) == b.approved()
    return dict(sha256=b.SHA, source=name, **summary(ref))


if __name__ == "__main__":
    name = sys.argv[1]
    result = exercise(name, Path(sys.argv[2]).resolve())
    print(result, flush=True)
    if name in b.SOURCES[:2]:
        tag = "agent" if name == "agent.py" else "dist"
        (b.HERE / (tag + "-transfer.json")).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
