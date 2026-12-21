"""Replay the preserved controls, isolated visits, mixed order and unwrapped calls."""
import json
import lzma
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared51 as s


def archived():
    return json.loads(lzma.decompress((s.T.HERE / "evidence.json.xz").read_bytes()))["pan"][s.ORIGINAL]


def controls(path, mod):
    expected = archived()
    rows = {}
    for case in s.T.panel():
        key = "/".join(case[:3])
        assert key not in rows
        rows[key] = s.T.run_one(mod, path, case)
    diff = [k for k in rows if rows[k] != expected[k]]
    print("Previously reviewed panel", len(rows), "differences", len(diff), diff[:3], flush=True)
    assert rows.keys() == expected.keys() and len(rows) == 774
    return rows


def replay(arm, w):
    rows = json.loads((w / "episodes" / (arm + ".json")).read_bytes())
    all_cases = list(s.cases())
    sample = [all_cases[12 * i + n] for i, n in [
        (0, 0), (1, 6), (2, 1), (6, 8), (7, 0), (9, 0), (10, 2), (13, 0), (15, 5), (18, 7), (20, 2), (22, 8)]]
    keys = ["/".join(case[:3]) for case in sample]
    seq = list(range(len(sample)))
    orders = dict(reverse=seq[::-1], repeated=seq + seq, mixed=seq[::2] + seq[1::2])
    fresh = {}
    for case in sample:
        fresh.update(s.play(arm, [case]))
    assert fresh == {k: rows[k] for k in keys}
    unwrapped = {}
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "trial.py"
        path.write_text(s.trial(arm))
        for order, schedule in orders.items():
            mod = s.h.load_agent(path, s.h.Clock(), None)
            for i in schedule:
                assert s.session(mod, path, sample[i]) == fresh[keys[i]], (order, i)
        mod = s.h.load_agent(path, s.h.Clock(), None)
        for sid, mode, label, edit in all_cases:
            if label not in ("shared", "paired", "reverse"):
                continue
            key = f"{sid}/{mode}/{label}"
            r = s.h.run_one(sid, stub=mode, source=str(path), module=mod, edit=edit, keep=True)
            assert not r["crashes"] and r["steps"] <= r["max_steps"]
            log = [(e["tool"], e["args"]) for e in r["log"]]
            result = dict(grade=r["grade"], final=r["final"], why=r["reason"], steps=r["steps"], calls=r["model_calls"],
                          cost=r["stub_cost"], events=r["events"], veto=r["vetoes"], disclosed=r["need_disclosed"],
                          actions=s.pin.digest(json.dumps(log, sort_keys=True).encode()))
            assert result == {k: rows[key][k] for k in result}, key
            unwrapped[key] = result
    print(arm, "isolated", len(fresh), "reused", sum(map(len, orders.values())), "direct", len(unwrapped), flush=True)
    return dict(keys=keys, fresh=fresh, orders=orders, unwrapped=unwrapped)


if __name__ == "__main__":
    s.init(Path(sys.argv[1]).resolve())
    w = Path(sys.argv[2])
    folder = w / "extra"
    folder.mkdir(exist_ok=True, parents=True)
    for arm in sys.argv[3:] or ("controls", "M", "AGQ"):
        if arm == "controls":
            with tempfile.TemporaryDirectory() as wd:
                path = Path(wd) / "trial.py"
                path.write_text(s.trial(s.FINAL))
                rows = controls(path, s.h.load_agent(path, s.h.Clock(), None))
        else:
            rows = replay(arm, w)
        (folder / ("replay-" + arm + ".json")).write_text(json.dumps(rows, sort_keys=True))
