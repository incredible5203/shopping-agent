"""Offline diagnostic of the team's two local builds. Run from private/oro.

No historical winner code runs. Model outputs, page, schema, item ownership
and question state are controlled inputs. The tests show branch behavior and
do not assert that a hidden model output or state occurred in Race 60.
"""
import ast
import csv
import hashlib
import json
import lzma
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


DIGESTS = {
    81: "638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94",
    84: "9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5",
}


HERE = Path(__file__).resolve().parent
TRAIN = HERE.parent
REPO = HERE.parents[3]


def offline(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class NoProxy:
    post_verbose = offline

    def __init__(self, *args, **kwargs):
        pass


def check_page(agent):
    # The same two page records and a valid cursor are visible on both reads.
    agent.shapes = {}
    agent.price_key = agent.stock_key = None
    agent.schemas = {"search": {"properties": {"cursor": {"type": "string"}}}}
    page = {"results": [{"id": "one"}, {"id": "two"}], "count": 20, "next": "abc"}
    good = {"rows": "results", "count": "count", "next": "next", "next_arg": "cursor"}
    attempts = []

    def shape_reader(*args):
        attempts.append(1)
        return {} if len(attempts) == 1 else good

    agent.ask_shape = shape_reader
    assert agent.paging("search", page) is None
    assert agent.paging("search", page) is None
    assert len(attempts) == 1 and agent.shapes == {"search": None}
    # Diagnostic control only. Reset the test fixture's cache so the same
    # page is interpreted under the supplied second model output.
    agent.shapes = {}
    assert agent.paging("search", page) == (20, 2, "cursor", "abc")
    assert len(attempts) == 2
    assert agent.paging("search", page) == (20, 2, "cursor", "abc")
    assert len(attempts) == 2


def check_question(agent):
    # Last available question after a non-crowded answer that disclosed no fact.
    agent.limits = types.SimpleNamespace(list_short=3, list_pair=2, list_wide=4, list_last=3)
    agent.wide_ok = False
    agent.msgs_free = lambda: 1
    agent.told_about = lambda *args: False
    agent.plan_order = []
    agent.ask_mode = "lists"
    labels = ["pattern", "material", "plate type", "color", "pack size"]
    agent.set_lanes({1: labels})
    agent.settle(1, labels[:2], False, [], False)
    assert agent.lane_used[1] == {"pattern", "material"}
    assert agent.next_ask(agent.lanes, agent.lane_found, agent.lane_spent,
                          agent.lane_used) == (1, ["plate type", "color", "pack size"])
    # The same uninterpreted reply to a single field leaves the second field available.
    agent.set_lanes({1: labels})
    agent.settle(1, labels[:1], False, [], False)
    assert agent.next_ask(agent.lanes, agent.lane_found, agent.lane_spent,
                          agent.lane_used) == (1, ["material", "plate type", "color"])


def check_ownership(agent, item):
    # Hold the selected aisle-key fixed. The second item has no literal match.
    agent.category_key = lambda: "aisle"
    agent.owners_seen = {}
    agent.adopted = {}
    agent.items = [item("pepper", "Pepper", 1, []), item("mug", "Mugs", 1, [])]
    agent.rows = agent.full = {"a": {"aisle": "Pepper"}, "b": {"aisle": "Drinkware"},
                               "c": {"aisle": "Sports Watches"}}
    assert [agent.owner_of(k) for k in ("Pepper", "Drinkware", "Sports Watches")] == [1, 0, 0]
    agent.adopt_labels()
    assert agent.adopted == {"Drinkware": 2, "Sports Watches": 2}
    agent.rows["d"] = {"aisle": "Mugs"}
    agent.adopt_labels()
    assert agent.owner_of("Sports Watches") == 2
    # With a direct category match from the beginning, the unrelated aisle stays unowned.
    agent.adopted = {}
    agent.owners_seen = {}
    agent.adopt_labels()
    assert agent.owner_of("Sports Watches") == 0


class EndOfEdit(Exception):
    pass


def stop_at_format(*args):
    raise EndOfEdit


def cart_agent(loom, name, verbs):
    if name == "HoldSelection":
        props = {"ListingNumber": {"type": "string"}, "NumberWanted": {"type": "integer", "minimum": 0}}
    else:
        props = {"whichItemId": {"type": "string"}, "amountWanted": {"type": "integer", "minimum": 1},
                 "stepKind": {"type": "string", "enum": verbs}}
    schema = dict(type="object", properties=props, required=list(props), additionalProperties=False)
    tools = [dict(type="function", function=dict(name=name, description="Update cart", parameters=schema))]
    view = dict(query="Buy items", tools=tools, max_steps=180)
    agent = loom(dict(environment=dict(binding={}, policy_view=view)))
    agent.roles = {"cart": name}
    agent.env = types.SimpleNamespace(kept=True, call=offline, step=0)
    agent.models.send = offline
    agent.absorb = lambda *a: None
    agent.show = stop_at_format
    return agent


def check_verbs(loom):
    for verbs in (["place", "drop"], ["drop", "place"]):
        agent = cart_agent(loom, "holdToCart", verbs)
        agent.rows["pid"] = {"id": "pid"}
        add, = agent.cart_calls({"pid": 1}, [])
        assert add["stepKind"] == verbs[0]
        agent.note_cart("holdToCart", dict(whichItemId="pid", amountWanted=1, stepKind="place"),
                        {"fine_result": True})
        assert agent.cart_lines == ({"pid": 1} if verbs[0] == "place" else {})


def check_rephrased_change(loom, item):
    """Same structured withdrawal twice. Only the surface wording varies."""
    above, below = "height: at least 5 cm", "height: at most 12 cm"
    message = "You can forget the upper height limit now."
    for second, expected in [(message, [below]), ("I no longer need a maximum height.", [below, above])]:
        a = cart_agent(loom, "HoldSelection", [])
        a.items = [item("planter", "planters", 1, [above, below])]
        a.ledger = lambda: "planter with lower and upper height bounds"
        a.record_spending = lambda *args: False
        a.ask = lambda *args: {"kind": "change", "drop": [{"item": 1, "need": below}]}
        for text in (message, second):
            lines = a.loose_lines({"notices": [text]})
            if lines:
                a.take_note(lines)
        assert a.items[0].dropped == expected, a.items[0].dropped


def check_startup(loom):
    """Reuse the jasmine reader fixture with the same five pairs of descriptions."""
    controls = runpy.run_path(str(TRAIN.parent / "race60-Codex_jasmine/start_jasmine.py"))
    for label, descriptions, _ in controls["CASES"]:
        for buy, leave in controls["PAIRS"]:
            tools = []
            for name, description in zip((buy, leave), descriptions):
                params = dict(type="object", properties={}, required=[], additionalProperties=False)
                tools.append(dict(type="function", function=dict(name=name, description=description,
                                                                  parameters=params)))
            view = dict(query="Buy a lamp.", tools=tools, max_steps=60)
            agent = loom(dict(environment=dict(binding={}, policy_view=view)))
            agent.ask_brief = lambda: dict(roles=dict(buy=buy, refuse=leave), buy_args={}, refuse_args={},
                                           items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])
            agent.first_moves = stop_at_format
            agent.env.call = agent.models.send = offline
            try:
                agent.run()
            except EndOfEdit:
                pass
            else:
                raise AssertionError((label, buy, leave))
            assert agent.step == agent.calls == 0
            assert agent.ending_action(buy, {}) == "purchase" and agent.ending_action(leave, {}) == "decline"
            # With deliberately wrong reader roles, a distinct pair is classified backwards.
            agent.roles.update(buy=leave, refuse=buy)
            agent.split_ends(agent.brief)
            assert agent.ending_action(buy, {}) == "decline" and agent.ending_action(leave, {}) == "purchase"


def cases():
    common = json.loads((TRAIN / "summary-Codex_train.json").read_text())["agents"]["train"]["common_vs_kite"]
    steps = {t: max(m["steps"]) for t, m in common["same_carts"].items()}
    with (TRAIN / "episodes-Codex_train.csv").open() as f:
        ids = {x["url"].split("/")[-2] for x in csv.DictReader(f)
               if x["agent"] == "train" and x["validator"] == "5FRa6" and x["task"] in steps}
    with lzma.open(TRAIN / "feedback-Codex_train.jsonl.xz", "rt") as f:
        for line in f:
            x = json.loads(line)
            if x["episode_result_id"] in ids:
                yield x, steps[x["task_id"]]


def replay(loom, x, step):
    """Feed only issued edits through one internal accounting path. No new decisions."""
    tool = "HoldSelection" if x["family"] == "w-9e21f67f70e9" else "holdToCart"
    agent = cart_agent(loom, tool, ["place", "drop"])
    calls = [c for turn in x["interaction"] for c in turn["calls"]]
    for i, c in enumerate(calls, 1):
        if c["tool_name"] == tool:
            args = c["args"]
            agent.env.step = i
            pid = args.get("ListingNumber", args.get("whichItemId"))
            agent.rows[pid] = {"id": pid}
            agent.act = lambda *args: dict(observation=c["observation"])
            try:
                agent.carry_out([], 0, tool, args, "", "", False, None, False, set())
            except EndOfEdit:
                pass
            else:
                raise AssertionError("Accounting path did not reach formatting")
        if i == step:
            held, saved = dict(agent.cart_lines), set(agent.built)
            assert held
            raw = c["observation"]
            rows = raw.get("bag_items", raw.get("selection"))
            assert held == {r.get("id", r.get("pid_ref")): r.get("units", r.get("item_pieces")) for r in rows}
    return dict(matched_step=step, held=held, last=dict(agent.cart_lines),
                overwritten=saved != set(agent.built), missing=sorted(held.keys()-agent.cart_lines.keys()))


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = NoProxy
    versions, trees = {}, {}
    samples = list(cases())
    assert len(samples) == 7
    with patch.dict(sys.modules, {"src.agent.proxy_client": proxy}):
        for version, expected in DIGESTS.items():
            source = REPO / f"forks/fork_2/agent_v{version}.py"
            assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
            tree = ast.parse(source.read_bytes())
            trees[version] = {(cls.name, fn.name): ast.dump(fn) for cls in tree.body if isinstance(cls, ast.ClassDef)
                              for fn in cls.body if isinstance(fn, ast.FunctionDef)}
            code = runpy.run_path(str(source))
            loom = code["Loom"]
            for check in [check_page, check_question, check_ownership]:
                agent = object.__new__(loom)
                agent.scope, agent.trace = [], []
                if check == check_ownership:
                    check(agent, code["Item"])
                else:
                    check(agent)
            check_verbs(loom)
            check_startup(loom)
            check_rephrased_change(loom, code["Item"])
            versions[version] = {x["task_id"]: replay(loom, x, step) for x, step in samples}
    assert trees[81].keys() == trees[84].keys()
    different = sorted(".".join(k) for k in trees[81] if trees[81][k] != trees[84][k])
    assert sorted(x.split(".")[-1] for x in different) == ["note_reply", "whole_cart"]
    assert versions[81] == versions[84]
    assert sum(r["overwritten"] for r in versions[81].values()) == 4
    assert sum(bool(r["missing"]) for r in versions[81].values()) == 6
    print(json.dumps(dict(top_level_class_methods=len(trees[81]), changed=different,
                          disclosed_write_replay=versions[81]), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
