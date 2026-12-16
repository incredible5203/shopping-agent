"""Offline, independent checks of shared terminal routing. Run with Python -B."""
import hashlib
import importlib.util
import json
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[3]
STAGES = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parents[3] / "local-runs/anthony-2026-12-16/f3v9"
PINS = {
    "v8-recovery": "edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938",
    "endings": "7954635cabbe7ed78f2a3264f27650ede769114f54ff60955b614375e75bdeac",
    "full": "2cc3596e2b02c6f6ecd30b9bca95b07127764ca9f691f0b3c408b265eb37e027",
    "combined9": "f2b155aa91f00900cdac349113a90d374f53d8f690cc8153dededa256cad5a10",
    "checkout": "163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10",
}
TOOL = "settle"
WIRE = []


class Offline:
    def __init__(self, **kwargs):
        pass

    def post_verbose(self, path, body):
        assert path == "/environment/call" and body["action"]["name"] == TOOL
        WIRE.append(deepcopy(body["action"]["args"]))
        return SimpleNamespace(error=None, data=dict(step=body["step"], finished=True, observation={"received": True}))


def load(stage):
    file = (ROOT / "candidates" if stage == "v8-recovery" else STAGES) / stage / "agent.py"
    assert hashlib.sha256(file.read_bytes()).hexdigest() == PINS[stage]
    sys.modules["src.agent.proxy_client"] = SimpleNamespace(ProxyClient=Offline)
    spec = importlib.util.spec_from_file_location("candidate", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def obj(properties, *required):
    return dict(type="object", properties=properties, required=list(required), additionalProperties=False)


def case(props, required, order, decline, *, doc="", roles=None, swapped=False, steps=1):
    fn = dict(name=TOOL, description=doc, parameters=obj(props, *required))
    view = dict(query="Buy one mug only with my approval.", max_steps=steps,
                opening={"cart": [{"sku": "mug10", "quantity": 1}]}, tools=[dict(type="function", function=fn)])
    brief = dict(items=[dict(name="mug", quantity=1)], roles=roles or dict(buy=TOOL, refuse=TOOL),
                 process=[dict(step="Get approval before ordering", when="order", messages=1)],
                 buy_args=decline if swapped else order, refuse_args=order if swapped else decline)
    return dict(problem=dict(environment=dict(binding={}, policy_view=view)), brief=brief, order=order, decline=decline)


def fixtures():
    submit = dict(type="boolean", description="If true, place the order. Otherwise end without purchase.")
    insurance = obj({"decline": dict(type="boolean", description="Decline shipment insurance only.")}, "decline")
    doc = "Finalize the prefilled cart. Only submit controls purchase. Insurance is optional."
    order = {"submit": True, "insurance": {"decline": True}}
    args = (dict(submit=submit, insurance=insurance), ["submit"], order, {"submit": False})
    yield "nested", case(*args, doc=doc)
    yield "nested_12_steps", case(*args, doc=doc, steps=12)
    yield "omit_add_on", case(args[0], args[1], {"submit": True}, args[3], doc=doc)
    yield "explicit_mapping", case(*args, doc=doc + " submit=true means buy. submit=false means decline.")
    yield "explicit_decline", case(dict(decline={"type": "boolean"}), ["decline"],
                                   {"decline": False}, {"decline": True})
    for key in ["resolution", "action"]:
        for sibling in ["", "locale"]:
            fields = {key: dict(type="string", enum=["purchase", "decline"])}
            fixed = {}
            if sibling:
                fields[sibling] = dict(type="string", enum=["en", "fr"])
                fixed[sibling] = "en"
            yield key + ("_locale" if sibling else ""), case(
                fields, list(fields), {key: "purchase", **fixed}, {key: "decline", **fixed},
                doc=f"Select purchase or decline in {key}. Locale controls receipt language only.")
    for swapped in [False, True]:
        yield "reference_" + ("swapped" if swapped else "normal"), case(
            dict(action=dict(type="string", enum=["purchase", "decline"]),
                 reference=dict(type="string", description="Echo the merchant reference M42 unchanged.")),
            ["action", "reference"], dict(action="purchase", reference="M42"),
            dict(action="decline", reference="M42"), swapped=swapped)
    yield "role_missing", case(dict(action=dict(type="string", enum=["purchase", "decline"])),
                               ["action"], dict(action="purchase"), dict(action="decline"), roles=dict(refuse=TOOL))
    yield "opaque", case(dict(code=dict(type="string", enum=["A", "B"])), ["code"], dict(code="A"), dict(code="B"))
    yield "documented", case(dict(code=dict(type="string", enum=["A", "B"])), ["code"],
                             dict(code="A"), dict(code="B"), doc="code=A means buy. code=B means decline.")
    yield "multi_buy", case(dict(mode=dict(type="string", enum=["purchase", "order", "decline"])),
                            ["mode"], dict(mode="purchase"), dict(mode="decline"))


def probe(m, f):
    # Only model replies and the proxy are synthetic. Exercise the original entrypoint and dispatch.
    turns = []

    def think(self, *args, **kwargs):
        if not self.brief:
            return dict(content=json.dumps(f["brief"]))
        if turns:
            action = turns.pop()
            return dict(tool_calls=[dict(id="t", function=dict(name=TOOL, arguments=json.dumps(action)))])
        return dict(content="")

    m.Cairn.think = think
    c = m.Cairn(deepcopy(f["problem"]))
    c.read_request()
    assert c.gate_due("order") and c.approval_due()
    obj = {"wire": {}, "classify": [c.ending(TOOL, f[k]) for k in ("order", "decline")],
           "decline_selected": c.ending_args("refuse"), "approval_faults": c.buy_faults()}
    assert any("approved" in s for s in obj["approval_faults"])
    for route in ["act_order", "act_decline", "main_idle", "main_order", "main_decline"]:
        WIRE.clear()
        if route.startswith("act"):
            c = m.Cairn(deepcopy(f["problem"]))
            c.read_request()
            c.act(TOOL, deepcopy(f[route.split("_")[1]]))
        else:
            if route != "main_idle":
                turns.append(f[route.split("_")[1]])
            reply = m.agent_main(deepcopy(f["problem"]))
            assert not turns
            assert WIRE == [json.loads(e["tool_call"]["arguments"]) for e in reply if "tool_call" in e]
        assert len(WIRE) <= 1
        args = WIRE[0] if WIRE else None
        if args is not None:
            obj["wire"][route] = args
        # Independently compare actual payloads with the known merchant contracts.
        if args is None:
            result = "stop"
        elif args == f["order"]:
            result = "purchase"
        elif args == f["decline"]:
            result = "decline"
        elif "submit" in args and type(args["submit"]) is bool:
            result = "purchase" if args["submit"] else "decline"
        else:
            result = {"changed_payload": args}
        obj[route] = result
    return obj


def main():
    cases = dict(fixtures())
    out = {}
    for stage in PINS:
        mod = load(stage)
        out[stage] = {key: probe(mod, value) for key, value in cases.items()}
    last = out["checkout"]
    for k in ["nested", "nested_12_steps"]:
        for route in ["main_idle", "main_decline", "main_order", "act_order"]:
            assert last[k]["wire"][route] == cases[k]["order"]
    assert last["omit_add_on"]["main_idle"] == "stop"
    assert last["role_missing"]["act_order"] == "purchase"
    assert last["reference_swapped"]["wire"]["main_idle"]["reference"] != "M42"
    assert last["reference_normal"]["wire"]["main_idle"]["reference"] == "M42"
    assert last["explicit_mapping"]["main_idle"] == "decline"
    assert out["v8-recovery"]["nested"]["main_idle"] == "stop"
    assert out["v8-recovery"]["resolution_locale"]["main_idle"] == "decline"
    assert last["resolution_locale"]["main_idle"] == "stop"
    print(json.dumps(dict(pins=PINS, inputs=cases, results=out), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
