"""Re-run the four affected groups with each of the three candidate edits alone."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v50"), str(HERE.parent / "v51-plan")]
import panels50 as controls

ARM = {
    "M": "11c9f331fdb6d28d9bc6b19722d13ed72993946023abe24e52d783ce7fe466b1",
    "E": "e3d3dc613951b47446c94d98af568e67fd7e49b491b41ae451e2a44005b1e489",
    "F": "9ab152392b5da61decec4902841d3f4448b5ac81ae9c6d534facb6ab550ddff9",
}
KEYS = ("study/control", "study/full", "study/visits", "fresh")
RESULT = HERE / "suite51-arms.json"


def replay(job):
    from transfer51 import trial
    arm, study, lab = job
    raw = trial(arm)
    assert sha256(raw.encode()).hexdigest() == ARM[arm]
    runner = controls.frozen
    runner.init(raw, lab)
    if not study:
        runner.old.old.init(raw, lab)
    out = {}
    for key in KEYS:
        if key.startswith("study/") == study:
            out[key] = json.loads(json.dumps(runner.panel(key)))
            print(arm, key, len(out[key]), flush=True)
    return arm, controls.digests(out)


def verify(before, after):
    d = json.loads(RESULT.read_bytes())
    for arm, ref in [("M", before), ("E", after), ("F", before)]:
        assert d[arm] == {"sha256": ARM[arm], "groups": controls.digests({k: ref[k] for k in KEYS})}
    assert d.keys() == ARM.keys()


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == controls.ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    jobs = [(a, family, args.lab.resolve()) for family in (True, False) for a in ARM]
    result = {arm: dict(sha256=digest, groups={}) for arm,digest in ARM.items()}
    with ProcessPoolExecutor(3) as pool:
        for key, data in pool.map(replay, jobs):
            assert not result[key]["groups"].keys() & data.keys()
            result[key]["groups"].update(data)
    if args.record:
        RESULT.write_text(json.dumps(result, sort_keys=True, indent=1) + "\n")
    assert result == json.loads(RESULT.read_bytes())
    from suite51 import compare
    old = controls.expected()
    verify(old, compare(old)[0])
    print("All three single-edit variants verified")
