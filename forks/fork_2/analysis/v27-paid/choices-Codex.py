"""Locate the failed presentation checks on verified v27 histories with local choice holds."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
REPLAY = runpy.run_path(str(HERE / "impact-Codex.py"))
R = REPLAY["R"]


def observe(path, ep, disk, rows, expected):
    exits = Counter()

    def profile(frame, event, value):
        if (event != "return" or value is not False or frame.f_code.co_name != "offer_choices"
                or frame.f_back.f_code.co_name != "act"):
            return
        f = frame.f_locals
        a = f["self"]
        if frame.f_code is not type(a).offer_choices.__code__:
            return
        report = dict(line=frame.f_lineno, matching_items=len(f.get("match", [])),
                      messages_left=a.msg_limit - a.msg_used, shelf_word="shelf" in f.get("step", "").lower())
        for key in ("pool", "ids", "fields"):
            if key in f:
                report[key] = len(f[key])
        exits[json.dumps(report, sort_keys=True)] += 1

    rows.sort(key=lambda r: r["call"])
    assert [r["call"] for r in rows] == list(range(1, ep["inference_calls"]+1))
    old = sys.getprofile()
    try:
        sys.setprofile(profile)
        actual = REPLAY["trace"](path, ep, disk, rows, expected["clock"] == "provider estimate")
    finally:
        sys.setprofile(old)
    actual.pop("states", None)
    assert actual["exact"] and actual == expected["native"]
    assert sum(exits.values()) == actual["events"]["choice_no_dispatch"]
    return [dict(json.loads(k), count=v) for k, v in sorted(exits.items())]


def main(root):
    impact = REPLAY["read"](HERE / "impact-Codex.json")
    R["PLAN"]["HISTORY"] = REPLAY["read"](HERE / "results-Codex.json")["cells"]
    cases = {(r["cell"], r["task"]): r for r in impact["episodes"] if r["native"].get("holds")}
    out = []
    for name in sorted({c for c,t in cases}):
        for path, ep, disk, rows in R["records"]("v27", root, name):
            assert REPLAY["sha"](path) == impact["sources"]["v27"]
            expected = cases.get((name, ep["task"]))
            if expected:
                out.append(dict(cell=name, task=ep["task"], contacts=expected["contacts"],
                                exits=observe(path, ep, disk, rows, expected)))
    assert len(out) == len(cases)
    return dict(source=impact["sources"]["v27"], episodes=out)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    print(json.dumps(main(Path(sys.argv[1])), indent=2))
