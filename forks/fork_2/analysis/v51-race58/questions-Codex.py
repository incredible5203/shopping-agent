"""Control the dialogue interpretation channel and protect the final contact."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
from itertools import product

S = runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))
L = S["L"]
# The required fact is assigned before running the scripted buyer. Acquisition
# is measured separately from whether the order actually reached the store.
GOALS = {
    "split": ("Please ask one question at a time.", "color"),
    "unclear_color": ("Could you make that easier to follow?", "color"),
    "unclear_style": ("Could you make that easier to follow?", "style"),
    "open_style": ("I don't mind the color or material.", "style"),
    "open_color": ("I have no preference about either.", None),
}
VALUES = {"color": "blue", "style": "plain"}


def exercise(agent, case, slots, mode):
    answer, goal = GOALS[case]
    ep, shop = S["setup"](agent, [answer] + [S["ACK"]] * slots, [S["TELL"]])
    ep.set_lanes({1: ["color", "material", "style"]})
    ep.ask_mode = "lists"
    told = []

    def interpreted(batch, *_):
        _, question, text = batch[0]
        if len(shop.messages) == 1:
            split = case == "split" and mode != "ignore"
            if mode in ("narrow", "overspend") and case.startswith("unclear"):
                split = True
            return {"crowded": [1]} if split or mode == "always" else {}
        if goal and question.startswith("What " + goal + " "):
            assert text == VALUES[goal]
            return {"needs": [dict(item=1, need=goal + ": " + text)]}
        return {}

    ep.hear = interpreted
    assert ep.ask_next(told)
    initial = "color or material" if slots == 2 else "color, material or style"
    assert shop.messages[0] == f"What {initial} would you like for the basin?"
    queued = [r[1] for r in ep.follow_up]
    used = sorted(ep.lane_used[1])
    if ep.msgs_free() or (mode == "overspend" and case.startswith("unclear")):
        next_topic = "color" if queued else "style"
        shop.replies[0] = VALUES[goal] if next_topic == goal else "No preference."
        assert ep.ask_next(told)
        assert shop.messages[-1].startswith("What " + next_topic + " ")
    S["write"](ep, S["ONE"], 1)
    ep.tell_total(ep.order_steps())
    disclosed = ep.total_done([S["TELL"]])
    result = S["end"](ep, shop, True)
    assert not result["paid"] or disclosed
    return dict(result, acquired=bool(told) if goal else None, told=told, queued=queued,
                used_after_first=used, disclosed=disclosed)


def main():
    report, checks = {}, {}
    for arm in L["ARMS"]:
        L["load"](sys.argv[1], arm)
        path = L["F"] / "agent_v48.py" if arm == "v48" else Path(sys.argv[1]) / "arms" / (arm + ".py")
        agent = S["F"]["load"](str(path))
        checks[arm] = {}
        for mode in (["control", "ignore", "narrow", "always", "overspend"] if arm in ("ab", "u50") else ["control"]):
            rows = {f"{case}/{slots}": exercise(agent, case, slots, mode)
                    for case, slots in product(GOALS, (1, 2))}
            assert report.setdefault(mode, rows) == rows
            checks[arm][mode] = dict(sha256=hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                                     acquired=[k for k, v in rows.items() if v["acquired"]],
                                     missed_disclosure=[k for k, v in rows.items() if not v["disclosed"]])
    print(json.dumps(dict(comparisons=checks, histories=report), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
