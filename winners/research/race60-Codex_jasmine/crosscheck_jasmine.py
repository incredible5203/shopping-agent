"""Reconcile peer review denominators and test frozen helpers with public observations."""
import ast
import csv
import json
import runpy
import sys
import types
from collections import Counter
from pathlib import Path
from statistics import median
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from transfer_jasmine import FORK, frozen
from verify_jasmine import snapshot
from start_jasmine import Proxy, offline


def reviews():
    with (HERE / "tasks_jasmine.csv").open() as f:
        tasks = list(csv.DictReader(f))
    with (HERE / "episodes_jasmine.csv").open() as f:
        episodes = list(csv.DictReader(f))
    names = ("train", "jasmine", "kite", "Marklatte")
    inclusive = {t["task"] for t in tasks if int(t["field_passes"]) >= 121}
    peers = {t["task"] for t in tasks if int(t["field_passes"]) - sum(int(t[n]) for n in names) >= 117}
    assert (len(inclusive), len(peers), peers ^ inclusive) == (28, 29, {"t-244b08615a"})
    direct = {e["task"] for e in episodes if e["refusal"]}
    any_notice = {e["task"] for e in episodes if e["notice"] == "True"}
    assert (len(direct), len(any_notice), any_notice - direct) == (21, 22, {"t-1520de2737"})
    common = {t["task"] for t in tasks if int(t["field_passes"]) >= 182
              and not any(int(t[n]) for n in names[:-1])}
    assert len(common) == 4
    for name in names:
        print(name, "passes incl/excl/any notice",
              [sum(int(t[name]) for t in tasks if t["task"] in group)
               for group in (inclusive, peers, any_notice)], "four common tasks",
              Counter((e["end"], int(e["asks"]) > 0) for e in episodes
                      if e["task"] in common and e["agent"] == name))


def lineage():
    prior = None
    for ver in range(45, 50):
        tree = ast.parse((FORK / f"agent_v{ver}.py").read_bytes())
        defs = {}
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                for member in node.body:
                    if isinstance(member, ast.FunctionDef):
                        defs[node.name + "." + member.name] = ast.dump(member)
            elif isinstance(node, ast.FunctionDef):
                defs[node.name] = ast.dump(node)
        if prior:
            changed = {k for k in prior.keys() | defs.keys() if prior.get(k) != defs.get(k)}
            print("to version", ver, sorted(changed))
            assert changed <= {"Interview.hear_answer", "CartGate.property_conflict",
                               "Runtime.note_seen", "Loom.carry_out"}
        prior = defs


def sample():
    wanted = {"86b0fae4": 13, "78a3693b": 31, "d223ae04": 16, "0b7a9a61": 18, "1b10b8bf": 19}
    pages = {"01a236ea": [1], "0017a452": [1, 9]}
    items, samples = {}, {}
    sparse = Counter()
    products = set()
    for episode in snapshot("../race60-Codex_train/feedback-Codex_train.jsonl.xz"):
        key = episode["episode_result_id"][:8]
        for turn in episode["interaction"]:
            for call in turn["calls"]:
                tool, step = call["tool_name"], turn["step_index"]
                raw = call["observation"]
                obs = raw.get("nozupu", raw.get("fefobu", raw))
                if step in pages.get(key, []):
                    samples[tool] = obs
                if wanted.get(key) == step:
                    assert key not in items
                    items[key] = (next(x for x in obs["found_items_list"] if x["id"] == "p-516c2903bd11")
                                  if key == "0b7a9a61" else obs)
                if tool in {"LineUpListings", "InspectPage", "describe"}:
                    for product in obs.get("found_items_list", [obs]):
                        facts = product.get("facts") or product.get("features_table") or {}
                        if len(facts) == 1:
                            sparse[episode["family"]] += 1
                            products.add(product.get("id") or product.get("pid_ref"))
    assert items.keys() == wanted.keys() and len(samples) == 3
    print("single-field detail occurrences", sparse, "unique IDs", len(products))
    return items, samples


def browse(loom, name, obs):
    key = {"SearchListings": "ContinueFrom", "browseDepartment": "beginAt", "locateItems": "fromRowFrom"}[name]
    a = name == "SearchListings"
    schema = {"type": "object", "properties": {key: {"type": "string" if a else "integer"}}}
    tool = dict(type="function", function=dict(name=name, description="Search", parameters=schema))
    good = dict(rows="found_items_list" if a else "search_matches", count="result_count" if a else "all_matches",
                next="afterwards", next_arg=key, price="list_price_amount" if a else "unit_list_price", stock="in_stock")
    for label, reading in (("correct", good), ("empty", {}), ("invalid", dict(good, next_arg="missing"))):
        view = dict(query="Buy a lamp.", tools=[tool], max_steps=60)
        agent = loom(dict(environment=dict(binding={}, policy_view=view)))
        agent.roles = {"search": name}
        agent.env.call = agent.models.send = offline
        answers = [reading, good]
        agent.ask_shape = lambda *args: answers.pop(0)
        first = agent.paging(name, obs)
        second = agent.paging(name, obs)
        assert len(answers) == 1 and first == second and (first is not None) == (label == "correct")
        print(name, label, first, second)


def values(loom, items):
    checks = [
        ("86b0fae4", "packaging type", "bottle", True),
        ("86b0fae4", "pack type", "bottle", False),
        ("78a3693b", "height", "12.954 cm", True),
        ("78a3693b", "height", "5.1 inches", False),
        ("d223ae04", "resolution", "1080p", None),
        ("d223ae04", "megapixels", "8mp", True),
        ("0b7a9a61", "flavor", "honey peach", None),
        ("1b10b8bf", "material", "wood", None),
        ("synthetic_negative", "packaging type", "bottle", True),
        ("synthetic_metadata", "packaging type", "bottle", True),
    ]
    full = dict(items, synthetic_negative={"facts": {"packaging_type": "not a bottle", "color": "red"}},
                synthetic_metadata={"facts": {"packaging_type": "pouch", "color": "red"},
                                    "other": {"packaging_type": "bottle", "days": 3, "code": "x"}})
    for key, prop, text, expected in checks:
        got = loom.states_value(types.SimpleNamespace(full=full), key, prop, text)
        print(key, prop, text, got)
        assert got is expected


def zero_controls(source, proxy):
    """Bound the first acknowledged action. These runs do not grade shopping."""
    for buy, leave in (("FinalizeSelection", "PassRequest"), ("checkout", "passNow")):
        for mode, expected in {
            "control": (3, 1, 1), "paraphrase": (2, 0, 0), "model": (2, 0, 0),
            "receipt": (3, 1, 0), "init": (0, 0, None), "finished": (0, 0, None),
        }.items():
            model, requests = [], []
            brief = dict(roles=dict(buy=buy, refuse=leave, search="locateItems"),
                         buy_args={}, refuse_args={}, items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])

            class Stub(Proxy):
                def post_verbose(self, path, body, *args, **kwargs):
                    result = types.SimpleNamespace
                    if path == "/environment/call":
                        requests.append(body["action"]["name"])
                        if mode == "receipt":
                            return result(data=None, error=dict(status=400, body="test rejected"))
                        return result(data=dict(step=body["step"], finished=True,
                                                observation={"search_matches": []}), error=None)
                    assert path == "/inference/chat/completions"
                    model.append(bool(body.get("tools")))
                    if mode == "model":
                        return result(data=None, error=dict(status=402, body="insufficient credits"))
                    msg = dict(content=json.dumps(brief))
                    if body.get("tools"):
                        fn = dict(name="locateItems", arguments=json.dumps(dict(keywordsString="lamp")))
                        msg = dict(content="", tool_calls=[dict(id="t1", type="function", function=fn)])
                    return result(data=dict(choices=[dict(message=msg, finish_reason="stop")],
                                            usage={"cost": 0}), error=None)

            def tool(name, text, props):
                params = dict(type="object", required=list(props), properties=props, additionalProperties=False)
                return dict(type="function", function=dict(name=name, description=text, parameters=params))

            suffix = " and close this visit." if mode == "paraphrase" else "."
            tools = [tool(buy, "Place the order" + suffix, {}), tool(leave, "Decline the order" + suffix, {}),
                     tool("locateItems", "Search for items.", {"keywordsString": {"type": "string"}})]
            env = dict(policy_view=dict(query="Buy a lamp.", tools=tools, max_steps=60,
                                        finished=mode == "finished"), binding={})
            if mode == "init":
                del env["binding"]
            with patch.object(proxy, "ProxyClient", Stub):
                trace = runpy.run_path(str(source))["agent_main"](dict(environment=env))
            end = next((t["steps"] for t in trace if t["kind"] == "end"), None)
            kinds = {t["kind"] for t in trace}
            assert ("crash" in kinds) == (mode == "init")
            assert ("env_fail" in kinds) == (mode == "receipt")
            assert ("llm_fail" in kinds) == (mode == "model")
            assert (len(model), len(requests), end) == expected
            print(buy, mode, "model, environment, acknowledged steps", expected)



def qualification():
    inventory, = snapshot("qualification_jasmine.json.xz")
    records = {x["episode_result_id"]: x for g in inventory["generated_results"]
               if len(g["items"]["items"]) == 30 for x in g["items"]["items"]}
    assert len(records) == 60
    counts, results, steps, categories = Counter(), Counter(), [], set()
    for x in snapshot("qualifying_traces_jasmine.jsonl.xz"):
        i = records.pop(x["episode_result_id"])
        assert x["phase"] == "QUALIFYING" and x["task_id"] == i["item_id"]
        assert x["paid_reward"] == i["paid_reward"] == int(x["passed"])
        calls = [c for turn in x["interaction"] for c in turn["calls"]]
        assert len(calls) == x["tool_call_count"] == x["step_count"] == i["step_count"]
        assert sum(c["tool_name"] == "contact_customer" for c in calls) == 3
        steps.append(len(calls))
        results[x["termination_code"], x["failure_category"]] += 1
        cart = None
        for c in calls:
            tool, obs = c["tool_name"], c["observation"]
            counts[tool] += 1
            for r in [obs] + obs.get("listings_set", []):
                if r.get("aisle_name"):
                    categories.add(r["aisle_name"])
            if tool == "put_quantity":
                cart = None
            if tool == "trolley_contents":
                cart = obs["lines_lines"]
            if tool == "decline":
                assert set(c["args"]) == {"explanation_note"}
            if tool == "submit_purchase":
                assert c["args"] == {} and len(cart) == 1 and cart[0]["qty"] == 1
        assert calls[-1]["tool_name"] == ("submit_purchase" if x["termination_code"] == "placed_order" else "decline")
    assert not records and counts["submit_purchase"] == 53 and counts["decline"] == 7
    assert results["placed_order", None] == 46 and results["declined", None] == 4
    assert len(categories) == 20
    print("qualifying", results, "steps", min(steps), median(steps), max(steps), "aisle labels", len(categories))


def adaptive(loom, item):
    """Test assumptions from the train follow-up on jasmine itself. No store calls."""
    def fresh():
        agent = loom(dict(environment=dict(binding={}, policy_view=dict(query="Buy items.", tools=[], max_steps=60))))
        agent.env.call = agent.models.send = offline
        return agent

    low, high = "height: at least 5 cm", "height: at most 12 cm"
    msg = "You can forget the upper height limit now."
    for second, repeated in ((msg, False), ("I no longer need a maximum height.", False), (msg, True)):
        a = fresh()
        a.items = [item("planter", "planters", 1, [low, high])]
        a.ledger = lambda: "planter with lower and upper height bounds"
        a.ask = lambda *args: {"kind": "change", "drop": [{"item": 1, "need": high}]}
        for j, text in enumerate((msg, second)):
            lines = a.loose_lines({"notices": [text]}, fresh=bool(j and repeated))
            if lines:
                a.take_note(lines)
        assert a.items[0].dropped == ([high] if second == msg and not repeated else [high, low])
        print("drop", second, "fresh", repeated, a.items[0].dropped)
    for direct in (True, False):
        a = fresh()
        a.items = [item("pepper", "Pepper", 1, []), item("mug", "Mugs", 1, [])]
        a.category_key = lambda: "aisle"
        a.rows = a.full = {"a": {"aisle": "Pepper"}, "b": {"aisle": "Drinkware"},
                           "c": {"aisle": "Sports Watches"}}
        if direct:
            a.rows["d"] = {"aisle": "Mugs"}
        a.adopt_labels()
        a.rows["d"] = {"aisle": "Mugs"}
        a.adopt_labels()
        assert a.owner_of("Sports Watches") == (0 if direct else 2)
        print("mugs initially visible", direct, "watch owner", a.owner_of("Sports Watches"))
    a = fresh()
    a.set_lanes({1: ["pattern", "material", "color"]})
    a.settle(1, ["pattern", "material"], False, [], False)
    assert a.done_labels == {(1, "pattern"), (1, "material")}
    print("two topics without new fact", sorted(a.done_labels))
    for verbs in (["place", "drop"], ["drop", "place"]):
        props = {"whichItemId": {"type": "string"}, "amountWanted": {"type": "integer", "minimum": 1},
                 "stepKind": {"type": "string", "enum": verbs}}
        params = dict(type="object", required=list(props), properties=props, additionalProperties=False)
        fn = dict(name="holdToCart", description="Update cart", parameters=params)
        view = dict(query="Buy items.", tools=[dict(type="function", function=fn)], max_steps=60)
        a = loom(dict(environment=dict(binding={}, policy_view=view)))
        a.env.call = a.models.send = offline
        a.roles = {"cart": "holdToCart"}
        a.rows["pid"] = {"id": "pid"}
        add, = a.cart_calls({"pid": 1}, [])
        assert add["stepKind"] == verbs[0]
        a.note_cart("holdToCart", dict(whichItemId="pid", amountWanted=1, stepKind="place"),
                    {"fine_result": True})
        print("enum", verbs, "add encodes", add["stepKind"], "accepted place recorded", a.cart_lines)
        assert a.cart_lines == ({"pid": 1} if verbs[0] == "place" else {})



def main():
    qualification()
    reviews()
    lineage()
    items, pages = sample()
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = Proxy
    with patch.dict(sys.modules, {"src.agent.proxy_client": proxy}):
        for version in (45, 49):
            print("version", version)
            ns = runpy.run_path(str(frozen(version)))
            loom = ns["Loom"]
            adaptive(loom, ns["Item"])
            for name, obs in pages.items():
                browse(loom, name, obs)
            values(loom, items)
            zero_controls(frozen(version), proxy)


if __name__ == "__main__":
    main()
