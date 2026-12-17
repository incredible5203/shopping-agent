"""Inspect list handling immediately after reply classification on the pinned copy."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import Scenario, load_copy, setup


def settle(agent, mode):
    case = Scenario("none")
    q = setup(agent, case, 9, 1, False)
    q.ask_mode = "list"
    q.lanes = {1: ["color", "material", "width"]}
    labels = ["color", "material"]
    q.hv_heard = {"free": labels} if mode == "indifferent" else {}
    assert q.msgs_free() == 1
    before = q.list_now()
    q.settle(1, labels, [], [], mode == "crowded")
    out = dict(reply=mode, unclear=getattr(q, "hv_lists_unclear", False),
               used=sorted(q.lane_used[1]), list_mode=q.listing,
               width_before=before, width_after=q.list_now())
    assert not case.actions and not case.models
    assert out["unclear"] == (mode == "unclear")
    assert out["used"] == ([] if mode == "crowded" else labels)
    assert out["list_mode"] == (mode != "crowded")
    assert [before, out["width_after"]] == [3, 3 if mode == "crowded" else 8]
    return out


if __name__ == "__main__":
    assert __debug__
    agent = load_copy()
    print(json.dumps([settle(agent, mode) for mode in ("unclear", "indifferent", "crowded")], indent=2))
