"""Apply the basket probe to the cleanup control, then test both recorded waves offline."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
MATRIX = runpy.run_path(str(HERE / "matrix-Codex.py"))
BASKET = runpy.run_path(str(HERE / "baskets-Codex.py"))
REPLAY = runpy.run_path(str(HERE / "replay-Codex.py"))
JUDGE, LIB = REPLAY["JUDGE"], REPLAY["LIB"]


def recheck(text):
    """Revalidate instructions after the comparison and screen raw holds before it."""
    redundant = "or not self.read_room() or self.left()<self.finish_keep()+1"
    late = "if not self.open_rows(ids) or not self.read_room() or self.pending_write"
    assert text.count(redundant) == text.count(late) == 1
    return text.replace(redundant, "or not self.read_room() or re.search(HOLD_REPLY+'|'+APPROVAL_ASK,self.request,re.I)").replace(
        late, "if not self.open_rows(ids) or self.refusal_stands() or self.process or not self.read_room() or self.pending_write")


def stage(path, revised=False):
    source = (HERE.parents[1] / "agent_v25.py").read_text()
    assert sha256(source.encode()).hexdigest() == MATRIX["PIN"]
    text = BASKET["candidate"](MATRIX["clean"](source))
    if revised:
        text = recheck(text)
    assert len(text.encode()) < 900000
    with path.open("x") as out:
        out.write(text)
    return dict(sha256=LIB["digest"](path), bytes=len(text.encode()), room=899999-len(text.encode()))


def check(job):
    path, version, root, name = job
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    native = HERE.parents[1] / ("agent_" + version + ".py")
    base = HERE.parents[1] / "agent_v25.py"
    folder = root / f"{name}-{version}-s0"
    for filename, pin in REPLAY["HISTORY"][name][version]["records_sha256"].items():
        assert LIB["digest"](folder / filename) == pin
    records = defaultdict(list)
    with (folder / "calls.jsonl").open() as calls:
        for record in map(json.loads, calls):
            records[record["episode"]].append(record)
    _, episodes = JUDGE.load_run(folder, JUDGE.read(native.with_suffix(".json"))["artifact"]["sha256"],
                                 REPLAY["CELLS"][name][1])
    output = []
    for ep in sorted(episodes, key=lambda e: e["task"]):
        disk = JUDGE.read(folder / "worlds" / f"X0-{ep['task']}.json")
        rows = records[ep["episode"]]
        for clock in (False, True):
            original = REPLAY["run"](native, rows, ep, disk, clock)
            if original["same"]:
                break
        assert original["same"]
        frozen = original if version == "v25" else REPLAY["run"](base, rows, ep, disk, clock)
        trial = REPLAY["run"](path, rows, ep, disk, clock)
        verdict = bool(ep["verdict"]["correct"])
        output.append(dict(task=ep["task"], cell=name, credited=verdict,
                           prior=frozen, tested=trial, unchanged=trial==frozen))
    return version, output


def main(path, previous, current, revised=False):
    pin = stage(path, revised)
    jobs = [(path, ver, root, name) for name in REPLAY["CELLS"]
            for ver, root in (("v24", previous), ("v25", current))]
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for ver, cases in pool.map(check, jobs):
            grouped[ver].extend(cases)
    report = {}
    for ver, cases in grouped.items():
        changes = [r for r in cases if not r["unchanged"]]
        assert len(cases) == 74
        report[ver] = dict(episodes=len(cases), credited=sum(c["credited"] for c in cases),
            credited_with_identical_history=sum(c["credited"] and c["tested"]["same"] for c in cases),
            same_as_v25=sum(c["unchanged"] for c in cases), exact_native=sum(c["tested"]["same"] for c in cases),
            changed_vs_v25=changes)
    assert LIB["digest"](path) == pin["sha256"]
    return dict(trial=pin, comparisons=report)


if __name__ == "__main__":
    assert sys.argv[4:] in ([], ["--recheck"])
    print(json.dumps(main(*map(Path,sys.argv[1:4]), revised=bool(sys.argv[4:])), indent=2))
