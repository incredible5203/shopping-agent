"""Check for a read opportunity at an already budgeted model decision. Never consume a new reply."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "selection-Codex.py"))
R = S["REPLAY"]
JUDGE, LIB = R["JUDGE"], R["LIB"]


def source():
    raw = (HERE.parents[1] / "agent_v25.py").read_text()
    assert sha256(raw.encode()).hexdigest() == S["MATRIX"]["PIN"]
    base = S["MATRIX"]["clean"](raw)
    trial = S["recheck"](S["BASKET"]["candidate"](base))
    lo = trial.index("    @_soft(False)\n    def last_compare(")
    hi = trial.index("        return self.order_proven('last comparison')", lo)
    read = trial[lo:hi].replace("def last_compare(", "def compare_gap(") + "        return new\n\n"
    pos = base.index("    def decline_now(")
    return base[:pos] + read + base[pos:]


def probe(path, ep, disk, rows, provider, threshold):
    helper = LIB["timed_helper"]({25: path}) if provider else runpy.run_path(str(LIB["HELPER"]))
    helper["PATHS"][25] = path
    if provider:
        last = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - last["elapsed"] + row["elapsed"]
            - (last["response"]["created"] - row["response"]["created"]) for row in rows]
    LIB["offline"].configure_world(helper, disk)
    module = helper["module_for"](25)
    helper["run"].__globals__["module_for"] = lambda _: module
    cls = module.Loom
    call = cls.call_model
    seen = []
    branch = {}
    def before(self, kind, *args, **kw):
        if kind == "loop" and not self.env.kept and len(self.unheld_items()) == 1:
            signature = self.cart_revision(), tuple(self.unheld_items())
            if not seen or signature != seen[-1]:
                seen.clear()
            seen.append(signature)
            low_spend_room = self.cost >= self.limits.spend_soft
            reads = self.read_room()
            limited = 0 < reads <= self.tail() + 2
            eligible = (len(seen) >= threshold if isinstance(threshold, int) else
                        low_spend_room if threshold == "soft" else limited if threshold == "steps" else
                        limited or low_spend_room)
            if eligible:
                proxy = module._env
                world = proxy.world
                n = len(world.calls)
                prior = self.held_cart(), self.cost, self.msg_used
                proven = self.compare_gap()
                if n != len(world.calls):
                    assert world.calls[:n] == disk["calls"][:n]
                    assert world.canonical_observations[:n] == disk["canonical_observations"][:n]
                    assert [a["name"] for a in world.canonical_calls[n:]] == ["contrast_products"]
                    assert prior == (self.held_cart(), self.cost, self.msg_used)
                    assert not world.orders and not world.declines
                    model, messages = args[:2]
                    # Measure a hypothetical additive note. Do not send it or run the turn.
                    note = "An additional listing was compared. Check all requirements and permissions."
                    if proven:
                        note += " Review " + proven + "."
                    proposed = messages + [dict(role="user", content=note)]
                    branch.update(matched_requests=proxy.index, prior_store_actions=n, steps_left=self.left(),
                                  before_usd=round(prior[1],9), soft_usd=round(self.limits.spend_soft,9),
                                  read_room_before=reads, tail=self.tail(),
                                  note_bytes=len(note.encode()), fits_with_note=self.fits(model, proposed, kind),
                                  estimated_usd=round(self.call_guess(model,proposed,kind),9),
                                  original_usd=round(self.call_guess(model,messages,kind),9),
                                  eligible_addition=bool(proven), recorded_requests=len(rows))
                    raise helper["StopReplay"]()
        else:
            seen.clear()
        return call(self, kind, *args, **kw)
    cls.call_model = before
    result, actions = LIB["replay"](helper, 25, rows, ep)
    if branch:
        assert result["matched_calls"] == branch["matched_requests"]
        return branch
    return dict(native=bool(result.get("same")) and actions == disk["calls"],
                first_unmatched=result.get("first_change"))


def cell(job):
    path, root, version, name = job
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    native = HERE.parents[1] / ("agent_" + version + ".py")
    folder = root / f"{name}-{version}-s0"
    for filename, pin in R["HISTORY"][name][version]["records_sha256"].items():
        assert LIB["digest"](folder / filename) == pin
    records = defaultdict(list)
    with (folder / "calls.jsonl").open() as calls:
        for record in map(json.loads, calls):
            records[record["episode"]].append(record)
    _, episodes = JUDGE.load_run(folder, JUDGE.read(native.with_suffix(".json"))["artifact"]["sha256"],
                                 R["CELLS"][name][1])
    out = []
    for ep in sorted(episodes, key=lambda x:x["task"]):
        disk = JUDGE.read(folder / "worlds" / f"X0-{ep['task']}.json")
        rows = records[ep["episode"]]
        for clock in (False, True):
            if R["run"](native, rows, ep, disk, clock)["same"]:
                break
        else:
            raise ValueError(ep["task"])
        out.append(dict(version=version, cell=name, task=ep["task"], credited=ep["verdict"]["correct"],
                        trials={k:probe(path,ep,disk,rows,clock,k) for k in (1,2,3,"soft","steps","either")}))
    return out


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "read.py"
        path.write_text(source())
        assert path.stat().st_size < 900000
        jobs = [(path, Path(root), f"v{ver}", name) for ver,root in enumerate(sys.argv[1:],24)
                for name in ("K6", "KE6", "smoke-basket")]
        with ProcessPoolExecutor(max_workers=4) as pool:
            cases = [row for group in pool.map(cell,jobs) for row in group]
        assert len(cases) == 28
        print(json.dumps(dict(sha256=LIB["digest"](path), bytes=path.stat().st_size, cases=cases), indent=2))
