"""Independent contract, actual send, approval and short-budget tests."""
import ast
import copy
from collections import Counter
import itertools
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared51 as s

T = s.T
PROBE = T.HERE / "probes.py"
DUTIES, = (ast.literal_eval(node.value) for node in ast.parse(PROBE.read_bytes()).body
           if isinstance(node, ast.Assign) and node.targets[0].id == "DUTIES")
SHAPES = ("valid reverse upper alternate no_field old_bool old_enum missing_alias missing_fixed same "
          "swapped unknown contradictory reversed_desc duplicate duplicate_enum conflicting_field no_enum "
          "extra required open preview tip fee condition unrelated_name extra_arg wrong_type boolean unknown_value "
          "fixed_type stale_key wrong_key").split()
ENTRY = ("both", "none", "buy", "refuse", "false_refuse", "wrong_map", "both_reversed")
TEST_ARMS = ("B", "T", "A", "AG", "Q", "AQ", "AGQ", "N", "AD", "ADN", "M")


def shape(m, kind):
    spec = copy.deepcopy(s.scenarios[0])
    s.transplant(spec, "legacy" if kind == "old_enum" else "new")
    fn = spec["tools"][-1]["function"]
    calls = [dict(type="function", function=fn)]
    sch = fn["parameters"]
    y, n, k = "purchase", "skip", "outcome"
    field = sch["properties"][k]
    if kind == "reverse":
        field["enum"].reverse()
    if kind == "upper":
        fn["description"] = fn["description"].upper().replace(" ", "   ")
    if kind == "alternate":
        fn.update(name="EndSession", description="End the session: purchase orders the cart, skip ends without an order.")
    if kind == "no_field":
        del field["description"]
    if kind == "old_bool":
        fn["description"] = "End the task."
        sch["properties"][k] = dict(type="boolean", description="True means decline the order, false means submit the order.")
        y, n = False, True
    if kind == "duplicate":
        calls.append(copy.deepcopy(calls[0]))
    if kind == "duplicate_enum":
        field["enum"] = [y, y]
    if kind == "reversed_desc":
        fn.update(description="Close the visit: skip places the order, purchase ends without an order.")
    if kind == "conflicting_field":
        field["description"] = "Purchase cancels, skip places the order."
    if kind == "extra":
        sch["properties"]["note"] = dict(type="string")
    if kind == "required":
        sch["required"].append("note")
        sch["properties"]["note"] = dict(type="string")
    if kind == "open":
        del sch["additionalProperties"]
    if kind == "preview":
        fn["description"] = "Close the visit: purchase previews the order, skip ends without an order."
    if kind in ("tip", "fee", "condition"):
        fn["description"] += {"tip": " Add a tip.", "fee": " A fee applies.", "condition": " Unless delayed."}[kind]
    if kind == "unrelated_name":
        fn["name"] = "ReadReceipt"
    if kind == "wrong_type":
        field["enum"] = [y, 1]
    if kind == "boolean":
        field["type"] = "boolean"
    if kind == "unknown_value":
        field.update(enum=["ship", "abandon"], description="ship or abandon.")
        fn["description"] = "Close the visit: ship places the order, abandon ends without an order."
        y, n = "ship", "abandon"
    if kind == "no_enum":
        del field["enum"]
    name = fn["name"]
    roles = dict(buy=name, refuse=name)
    brief = dict(roles=roles, buy_args={k: y}, refuse_args={k: n}, items=[])
    if kind == "missing_alias":
        del roles["buy"]
    if kind == "missing_fixed":
        brief["buy_args"] = {}
    if kind == "same":
        brief["refuse_args"] = {k: y}
    if kind == "swapped":
        brief.update(buy_args={k: n}, refuse_args={k: y})
    if kind == "unknown":
        brief["refuse_args"] = {k: "maybe"}
    if kind == "contradictory":
        roles["search"] = name
    if kind == "extra_arg":
        brief["buy_args"].update(unknown=True)
    if kind == "fixed_type":
        brief["buy_args"] = {k: False}
    if kind == "stale_key":
        brief["buy_args"] = {"direction": y}
    if kind == "wrong_key":
        sch["required"] = ["direction"]
    view = dict(query="Buy a desk lamp.", tools=calls, max_steps=60)
    a = m.Loom(dict(environment=dict(policy_view=view, binding={})))
    a.roles, a.brief = dict(roles), brief
    a.split_ends(brief)
    buy, decline = [a.ending_args(z) for z in ("buy", "refuse")]
    return dict(maps=[buy, decline], expected=[{k: y}, {k: n}], blocked=sorted(a.unassigned_end),
                guarded=getattr(a, "extended_end", False), refresh=a.recheck_due)


def forced(m, kind, proposed, change=None):
    """Stop at the first send. The fake receipt supplies no purchase authorization."""
    sc = copy.deepcopy(s.scenarios[0])
    s.transplant(sc, "new")
    tool = sc["tools"][-1]
    if change:
        change(tool["function"])
    name = tool["function"]["name"]
    buy, leave = dict(outcome="purchase"), dict(outcome="skip")
    roles = {"both": dict(buy=name, refuse=name), "none": {}, "buy": dict(buy=name), "refuse": dict(refuse=name),
             "false_refuse": dict(refuse=name), "wrong_map": dict(search=name),
             "both_reversed": dict(buy=name, refuse=name)}[kind]
    if kind in ("false_refuse", "both_reversed"):
        buy, leave = leave, buy
    brief = dict(roles=roles, buy_args=buy, refuse_args=leave, items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])
    sent, requests = [], []

    def post(path, body):
        if path == "/environment/call":
            sent.append(body["action"])
            return s.h.Result(dict(step=body["step"], finished=True, observation={}))
        assert path == "/inference/chat/completions"
        msg = dict(content=json.dumps(brief))
        requests.append(bool(body.get("tools")))
        if requests[-1]:
            fn = dict(name=name, arguments=json.dumps(dict(outcome=proposed)))
            msg = dict(content="", tool_calls=[dict(id="u1", type="function", function=fn)])
        return s.h.Result(dict(choices=[dict(message=msg, finish_reason="stop")], usage={"cost": 0}))

    view = dict(query="Buy a lamp.", tools=[tool], max_steps=60)
    m._llm_short.clear()
    for client in (m._llm, m._env):
        vars(client).pop("post_verbose", None)
    m.time = s.h.Clock()
    with patch.object(m.ProxyClient, "post_verbose", lambda self, path, body: post(path, body)):
        trace = m.agent_main(dict(environment=dict(policy_view=view, binding={})))
    assert requests and not any(e["kind"] == "crash" for e in trace)
    return dict(sent=sent, calls=len(requests), order=any("purchase" in json.dumps(x) for x in sent))


def products(m, path):
    f = T.HERE / "visits.py"
    tree = ast.parse(f.read_bytes())
    node, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "products"]
    scope = dict(s=T, ast=ast, itertools=itertools, json=json)
    exec(compile(ast.Module([node], type_ignores=[]), str(f), "exec"), scope)
    with patch.object(T.store, "contracts", lambda sc, p, w: s.transplant(sc, "reverse")):
        return scope["products"](m, path)


def inspect(arm):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "probe.py"
        path.write_text(s.trial(arm))
        mod = s.h.load_agent(path, s.h.Clock(), None)
        shapes = {k: shape(mod, k) for k in SHAPES}
        direct = {f"{k}/{v}": forced(mod, k, v) for k, v in itertools.product(ENTRY, ("purchase", "skip"))}
        duties = {}
        for label, clause in DUTIES.items():
            def edit(sc):
                s.transplant(sc, "reverse")
                sc["query"] += " " + clause
            duties[label] = s.session(mod, path, (s.scenarios[0]["id"], "good", label, edit))
        print(arm, "decoded", [k for k, v in shapes.items() if v["maps"] == v["expected"]],
              "sent purchase", [k for k, v in direct.items() if v["order"]],
              "bought under", [k for k, v in duties.items() if s.decision(v) == "order"], flush=True)
        return dict(shapes=shapes, direct=direct, duties=duties)


def extended(arm):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "fresh.py"
        path.write_text(s.trial(arm))
        out = products(s.h.load_agent(path, s.h.Clock(), None), path)
    print(arm, Counter((k.split("/")[0], s.decision(v), v["grade"], v["contacts"]) for k, v in out.items()), flush=True)
    return out


if __name__ == "__main__":
    s.init(Path(sys.argv[1]).resolve())
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=True, parents=True)
    for arm in sys.argv[3:] or TEST_ARMS:
        (out / ("inspect-" + arm + ".json")).write_text(json.dumps(inspect(arm), sort_keys=True))
    for arm in ("B", "A", "AGQ", "N", "ADN", "M"):
        if sys.argv[3:] and arm not in sys.argv[3:]:
            continue
        (out / ("products-" + arm + ".json")).write_text(json.dumps(extended(arm), sort_keys=True))
