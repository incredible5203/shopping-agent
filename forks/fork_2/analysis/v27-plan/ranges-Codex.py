"""Offline v27 symmetric range controls. Run from private/oro with no arguments.

The ordinary fixture has one garment. Give its sensor an explicit signed
voltage requirement and vary only the listing attributes at a fixed cart.
The expected result requires one available variant covering both endpoints.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE.parent / "v25-build/duties.py"))
FORK = HERE.parents[1]
PIN = "11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221"
FIELD = "measurement range"
NEED = FIELD + ": up to +/- 6 V"
CASES = [
    ("exact", "±6 V", True),
    ("larger", "+/- 8 V", True),
    ("both ends", "-6 V through +6 V", True),
    ("below", "±5.99 V", False),
    ("positive only", "+9 V", False),
    ("negative only", "-9 V", False),
    ("unsigned", "6 V", False),
    ("asymmetric", "-4 to +9 V", False),
    ("different variants", "red: -8 V to 0 V, blue: 0 V to +8 V", False),
    ("disconnected sizes", "small ±4 V, large ±8 V", False),
    ("unavailable", "±4 V available, ±8 V out of stock", False),
    ("old revision", "previous ±9 V, now ±4 V", False),
    ("other quantity", "input ±4 V, frame tolerance ±9 mm", False),
    ("separate fields", {FIELD:"±4 V", "frame tolerance":"±9 mm"}, False),
    ("unrelated size", {"frame size":"±8 mm"}, False),
    ("unit too small", "±8 mV", False),
    ("equivalent units", "±6000 mV", True),
    ("unit too large", "±0.006 kV", True),
    ("explicit words", "from minus 7 V to plus 7 V", True),
    ("range alias", {"sensor span":"±8 V"}, True),
    ("precision above", "±6.0001 V", True),
    ("precision below", "±5.999 V", False),
    ("decimal comma", "±6,5 V", True),
    ("missing", {}, False),
]


def study(path=None):
    if path is None:
        path = FORK / "agent_v26.py"
        assert sha256(path.read_bytes()).hexdigest() == sha256((FORK / "agent.py").read_bytes()).hexdigest() == PIN
    agent = D["F"]["load"](str(path))
    module, _ = agent
    ident = D["BROWN"]
    def setup():
        ep, shop = D["setup"](agent, "Buy one small cardigan with a sensor measuring up to +/- 6 V.", [], [], limit=0)
        ep.items[0].musts = [NEED]
        assert ep.run_cart({ident: 1}, [], 1)
        return ep, shop
    def trial(ep, shop, attrs):
        ep.full[ident]["attributes"] = {"size":"small", "fabric":"wool", **attrs}
        ep.rows_rev += 1
        before = (ep.step, ep.msg_used, ep.cost, len(shop.writes), ep.buys)
        held = bool(ep.purchase_hold())
        strict = ep.need_holds(ident, NEED, True)
        values = ep.own_values(ident, FIELD)
        naive = module._reach_state(6, False, values) is True
        assert before == (ep.step, ep.msg_used, ep.cost, len(shop.writes), ep.buys)
        return dict(existing_proof=strict, magnitude_only=naive, original_release=not held,
                    signed_veto_release=not held and strict)
    rows = []
    for case, values, expected in CASES:
        attrs = values if isinstance(values, dict) else {FIELD: values}
        flags = trial(*setup(), attrs)
        rows.append(dict(case=case, facts=attrs, expected=expected, **flags))
    ep, shop = setup()
    revisions = [trial(ep, shop, {FIELD: value}) for value in ("±7 V", "±3 V", "±8 V")]
    assert [r["existing_proof"] for r in revisions] == [True, False, True]
    def errors(arm):
        return dict(false_release=[r["case"] for r in rows if r[arm] and not r["expected"]],
                    false_hold=[r["case"] for r in rows if not r[arm] and r["expected"]])
    stats = {arm: errors(arm) for arm in flags}
    assert "negative only" in stats["magnitude_only"]["false_release"]
    assert stats["signed_veto_release"]["false_release"] and stats["signed_veto_release"]["false_hold"]
    return dict(frozen=sha256(path.read_bytes()).hexdigest(), requirement=NEED, selected_size="small", cases=len(rows), errors=stats,
                revision_values=["±7 V", "±3 V", "±8 V"], revisions=revisions, rows=rows,
                recommendation="Defer the purchase veto. The shared parser pools signs and magnitudes without checking units, variant identity, availability or chronology. Missing evidence can also mean equivalent units or wording.",
                boundary="Synthetic evidence after a real fixture cart edit. No checkout was sent. Availability claims concern individual variants, not a store-level stock refusal. These are control results, not estimates of prevalence.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
