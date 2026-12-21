"""Offline v85 field direction tests. Supply unchanged control then candidate paths.

The control identifies existing behavior for unsupported schemas. Correctness is
specified independently for directed writes. Every mutation here is simulated.
"""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


def offline(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class Proxy:
    def __init__(self, *args, **kwargs):
        pass

    post_verbose = offline


def setup(loom, props, mode, action=True, required=True):
    mandatory = list(props) if required else [k for k in props if k != "units"]
    schema = dict(type="object", properties=props, required=mandatory, additionalProperties=False)
    tool = dict(type="function", function=dict(name="edit", description="Edit the cart line.", parameters=schema))
    view = dict(query="Buy two jars of jam and a pen.", tools=[tool], max_steps=42)
    a = loom(dict(environment=dict(binding={}, policy_view=view)))
    a.roles = {"cart": "edit" if action else "different"}
    a.env.call = a.models.send = offline
    a.rows = {k: {"id": k} for k in ("jam", "pen", "mug")}
    a.cart_lines = {"jam": 2, "pen": 1}
    return a


def contract(key, opts):
    return {"sku": {"type": "string"}, "units": {"type": "integer", "minimum": 1, "maximum": 9},
            key: {"type": "string", "enum": list(opts)}}


def exercise(loom, key, props, add, remove, action=True, required=True):
    a = setup(loom, props, key, action, required)
    before = copy.deepcopy([a.tools, a.schemas])
    plus = {"sku": "mug", "units": 2, key: add}
    minus = {"sku": "jam", "units": 2, key: remove}
    calls = a.cart_calls({"pen": 1, "mug": 2}, ["jam"]) if action else []
    have = a.whole_removal("edit", {"sku": "jam", key: remove})
    leave = a.whole_removal("edit", {"sku": "jam", key: add})
    edits = [a.cart_moves("edit", args) for args in (plus, minus)]
    a.run_count_calls = lambda seq, schema, name: seq
    repair = a.fix_counts([("jam", 2, 1)], 2) if action else []
    states = []
    for args in (minus, plus):
        a.checkout_permission = "old quote"
        ok = a.note_cart("edit", args, {"ok": True})
        states.append([ok, dict(a.cart_lines), a.checkout_permission])
    assert [a.tools, a.schemas] == before
    assert a.calls == a.step == 0
    return dict(calls=calls, have=have, leave=leave, edits=edits, repair=repair, states=states)


def expected(key, add, remove):
    plus = {"sku": "mug", "units": 2, key: add}
    minus = {"sku": "jam", "units": 2, key: remove}
    return dict(calls=[minus, plus], have=minus, leave={"sku": "jam", key: add},
                edits=[[("mug", False)], [("jam", True)]],
                repair=[minus, {"sku": "jam", key: add, "units": 1}],
                states=[[True, {"pen": 1}, None], [True, {"pen": 1, "mug": 2}, None]])


def denied_or_pending(loom, key, props, add, remove):
    for value, pending in [({"ok": False}, False), ({"pending": True}, True)]:
        a = setup(loom, props, key)
        a.checkout_permission = "old quote"
        ok = a.note_cart("edit", {"sku": "jam", "units": 2, key: remove}, value)
        assert not ok and a.cart_lines == {"jam": 2, "pen": 1}
        assert a.failed_edits == 1 and bool(a.pending_write) == pending
        if pending:
            assert a.checkout_permission is None
            yield a.checkout_quote_start[1]
        else:
            assert a.checkout_permission == "old quote"


def test(loom):
    strengths = []
    for key, verbs, reverse, required, permutation in itertools.product(
            ["stepKind", "verb_type", "operation", "action", "mode", "verb"],
            [("place", "drop"), ("add", "remove"), ("plus", "discard")],
            [False, True], [True, False], [False, True]):
        add, remove = verbs
        props = contract(key, verbs[::-1] if reverse else verbs)
        if permutation:
            props = dict(reversed(list(props.items())))
        observed = exercise(loom, key, props, add, remove, required=required)
        pending, = denied_or_pending(loom, key, props, add, remove)
        strengths.append((reverse, observed == expected(key, add, remove) and pending == {"pen": 1}))
    controls = []
    for key, opts in [("style", ["drop", "place"]), ("action", ["X", "Y"]),
                      ("mode", ["blue", "black"]), ("mode", ["remove", "append"]),
                      ("mode", ["drop", "place", "clear"]), ("verb_type", ["DECREASE", "ADD"])]:
        props = contract(key, opts)
        controls.append(exercise(loom, key, props, opts[1], opts[0]))
    for change in ("other enum", "unrelated", "description", "count", "role", "array", "missing"):
        props = contract("action", ["drop", "place"])
        if change == "other enum":
            props["size"] = {"type": "string", "enum": ["small", "large"]}
        if change == "unrelated":
            props["memo"] = {"type": "string"}
        if change == "description":
            props["action"]["description"] = "Special custom action selector"
        if change == "count":
            props["units"]["enum"] = [1, 2]
        if change == "array":
            props["all"] = {"type": "array", "items": {"type": "object", "properties": {
                "code": {"type": "string"}, "qty": {"type": "integer"}}}}
        if change == "missing":
            del props["units"]
        controls.append(exercise(loom, "action", props, "place", "drop", action=change != "role"))
    normal = setup(loom, {"sku": {"type": "string"}, "units": {"type": "integer", "minimum": 0}}, None)
    controls.append(normal.cart_calls({"mug": 1}, ["jam"]))
    assert controls[-1] == [{"sku": "jam", "units": 0}, {"sku": "mug", "units": 1}]
    return strengths, controls


def main():
    if not __debug__ or len(sys.argv) < 3:
        raise SystemExit("Supply the v84 control and then one or more candidate paths")
    local = types.ModuleType("src.agent.proxy_client")
    local.ProxyClient = Proxy
    control = None
    with patch.dict(sys.modules, {"src.agent.proxy_client": local}):
        for arg in sys.argv[1:]:
            path = Path(arg)
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if control is None:
                assert digest == "9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5"
            loom = runpy.run_path(arg)["Loom"]
            verdicts, guards = test(loom)
            if control is None:
                control = guards
            assert guards == control
            fixed = hasattr(loom, "cart_spec")
            assert all(ok == (fixed or not reverse) for reverse, ok in verdicts)
            print(json.dumps(dict(program=path.name, digest=digest, total=len(verdicts),
                                  forward=sum(ok for r, ok in verdicts if not r),
                                  reverse=sum(ok for r, ok in verdicts if r),
                                  other_unchanged=len(guards)), sort_keys=True))


if __name__ == "__main__":
    main()
