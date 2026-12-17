"""Recheck the native and v32 baskets before asking which trial first changes a prefix."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE.parent / "v32-plan/basket-history-Codex.py"))
C = runpy.run_path(str(HERE / "basket-Codex.py"))
G, I = H["G"], H["I"]


def run(job):
    lib = I["LIB"]
    original = H["observe"]
    plans = []

    def observe(*args):
        replay = lib["replay"]

        def wrap(helper, version, records, episode):
            module = helper["run"].__globals__["module_for"](version)
            cls = module.Loom
            previous = cls.set_lanes

            def capture(self, lanes):
                a = G["shadow"](self)
                spread = {}
                for c, k, _, values in a.key_table():
                    n = a.owner_of(c)
                    if n and len(values) > 1:
                        spread.setdefault(n, set()).add(k)
                state = []
                for n, labels in lanes.items():
                    varied = [key for key in labels if module._words(key) in spread.get(n, set())]
                    state.append(dict(owner=n, product=a.item(n).name, first=labels[:3],
                                      varied=varied[:3], count=len(labels)))
                free = a.msgs_free()
                plans.append(dict(at=a.step, free=free, process=bool(a.process), owners=a.plan_order[:],
                                  eligible=len(a.items)>1 and free<len(a.items) and not a.process, lanes=state))
                return previous(self, lanes)

            cls.set_lanes = capture
            try:
                return replay(helper, version, records, episode)
            finally:
                cls.set_lanes = previous

        lib["replay"] = wrap
        try:
            return original(*args)
        finally:
            lib["replay"] = replay

    H["run"].__globals__["observe"] = observe
    try:
        row = H["run"](job)
    finally:
        H["run"].__globals__["observe"] = original
    assert row["variants"]["layout"]["exact"]
    row["plans"] = plans
    return row


def main(root):
    sources = C["bodies"]()
    with TemporaryDirectory() as work:
        paths = {k: Path(work) / (k + ".py") for k in sources}
        for k, path in paths.items():
            path.write_text(sources[k])
        jobs = [(root, cell, i, paths) for cell, n in H["cells"] for i in range(n)]
        with ProcessPoolExecutor(2) as pool:
            rows = list(pool.map(run, jobs))
    ref = json.loads((HERE.parent / "v32-plan/basket-history-Codex.json").read_text())["episodes"]
    totals = {k: sum(row["control"][k] for row in rows) for k in ("actions", "requests")}
    assert totals == dict(actions=1220, requests=288)
    for previous, row in zip(ref, rows, strict=True):
        for k in ("cell", "task", "result", "cents", "first_edit", "contacts", "positions", "control"):
            assert previous[k] == json.loads(json.dumps(row[k])), (row["cell"], row["task"], k)
        row["positions"] = [dict(task=p["task"], grade=p["grade"], contacts=p["contacts"],
                                 proof=p.get("edit", {}).get("proof"), learned=p.get("edit", {}).get("learned"))
                            for p in row["positions"]]
    return dict(pins=C["pins"](sources), totals=totals,
                matched={k: sum(r["variants"][k]["exact"] for r in rows) for k in sources if k != "base"},
                plans=sum(len(r["plans"]) for r in rows),
                eligible=sum(p["eligible"] for r in rows for p in r["plans"]), episodes=rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
