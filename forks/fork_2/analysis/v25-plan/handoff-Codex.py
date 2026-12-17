"""What if the model loop hands off to the existing finish path on the second repeated hold?"""
from decimal import Decimal
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
RETRY = runpy.run_path(str(HERE / "retries-Codex.py"))
PIN, PLAN, LIB = (RETRY[k] for k in ("PIN", "PLAN", "LIB"))


class HandOff(BaseException):
    pass


def experiment(ep, disk, rows, case):
    if case["clock"] == "provider":
        helper = LIB["timed_helper"]({24: PIN})
        last = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - last["elapsed"] + r["elapsed"]
            - (last["response"]["created"] - r["response"]["created"]) for r in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][24] = PIN
    LIB["offline"].configure_world(helper, disk)
    mod = helper["module_for"](24)
    helper["run"].__globals__["module_for"] = lambda _: mod
    cls = mod.Loom
    original_answer, original_turns = cls.answer_turn, cls.turns
    mark = case["first"]
    changed = []

    def answer(self, content, calls):
        result = original_answer(self, content, calls)
        if self.loop_calls == mark["turn"] and not changed:
            assert self.step == mark["step"]
            changed.append(self)
            raise HandOff
        return result

    def turns(self, *args, **kwargs):
        try:
            return original_turns(self, *args, **kwargs)
        except HandOff:
            return

    cls.answer_turn, cls.turns = answer, turns
    recording, actions = LIB["replay"](helper, 24, rows, ep)
    engine, = changed
    assert actions[:mark["step"]] == disk["calls"][:mark["step"]]
    matched = recording["matched_calls"]
    if "first_change" in recording:
        assert matched + 1 == recording["first_change"]
    return dict(cell=case["cell"], task=ep["task"], cause=mark["cause"], step=mark["step"],
                maximum=disk["max_steps"], original_requests=len(rows), matched=matched,
                unmatched_at=recording.get("first_change"), finished=engine.finished,
                original_outcome=ep["verdict"]["category"], branch_grade=recording.get("verdict"),
                new_actions=[a["name"] for a in actions[mark["step"]:]],
                trailing_recorded_requests=len(rows)-matched,
                trailing_recorded_usd=str(sum(Decimal(str(r["cost"])) for r in rows[matched:])))


if __name__ == "__main__":
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    assert LIB["digest"](PIN) == PLAN["PLAN"]["HASHES"]["v24"]
    shadow = json.loads((HERE / "retries-Codex.json").read_text())
    out = []
    for case in shadow["records"]:
        if case["first"]:
            folder = Path(sys.argv[1]) / case["cell"]
            inputs = next(r for r in PLAN["load"](folder) if r[0]["task"] == case["task"])
            out.append(experiment(*inputs, case))
    print(json.dumps(out, indent=2))
