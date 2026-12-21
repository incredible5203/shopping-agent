"""One-sided terminal proof. Run historical regressions, fresh empty-cart sends and narrow shape checks."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import argparse
import itertools
import json
import lzma
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import correction50 as fix
import pin50 as pin
import transfer50 as transfer

LEDGER = HERE / "solo50.json.xz"
SUMMARY = HERE / "solo50-summary.json"
ARMS = ("v49", "initial", "P", "release")
CORE = ("Convert your selection to a purchase. The session ends after the action.",
        "End the task with no purchase. The conversation will end.")
PREVIEW = ("Preview a purchase.", "Exit without placing an order.")
OTHER = ("End the session by ordering the cart.", "End the session without an order.")
EXAMPLES = {
    "ordinary": (("pay","leave"),CORE),
    "alternative": (("submitOrder","declineRequest"),("Turn the bag into an order.","Refuse the order.")),
    "closure": (("checkout","declineOrder"),("Place the order and close this visit.","Decline the order and close this visit.")),
    "direction": (("buyNow","withdraw"),OTHER),
    "preview": (("pay","leave"),PREVIEW),
    "previewOther": (("buyNow","declinePurchase"),("Preview the purchase.","Decline the order.")),
    "conflict": (("leave","pay"),CORE),
    "inverted": (("pay","leave"),tuple(reversed(CORE))),
    "opaque": (("buyNow","declineOrder"),("Action A.","Action B.")),
    "conditional": (("pay","leave"),(CORE[0]+" A fee of 10 USD applies.",CORE[1])),
    "opposite": (("pay","leave"),("Exit without placing an order.","Preview a purchase.")),
    "incomplete": (("pay","leave"),(CORE[0],"Ask to leave.")),
}
ROLES = ("none","buy","refuse","buy+refuse","inverted")


def variants():
    t = pin.planning()
    result = dict(v49=t.BASE, initial=t.trial(pin.FINAL), P=fix.revise(t, "P"), release=fix.revise(t))
    assert pin.digest(result["initial"].encode()) == fix.ORIGINAL
    assert pin.digest(result["v49"].encode()) == pin.BASE
    assert result["release"] == pin.source("agent.py") == pin.source("dist/agent.py") == pin.approved()
    if (pin.FORK / "agent_v50.py").is_file():
        assert pin.source("agent_v50.py") == result["release"]
    return result


def historical():
    import exercise50
    exercise50.driver(pin.approved())
    import exercise19 as old
    out = {}
    for arm, code in variants().items():
        a = old.ex.load(code)
        m, s = old.shops.m, old.shops.s
        out[arm] = {"exit/alone": s.b.run(a, "exit/alone"),
                    "contract/named-claim": m.w.run(a, "contract/named-claim", factory=m.c.Extra),
                    "fresh/preview": old.lab.fresh.run(a.Loom)["preview"]}
    assert out["v49"] == out["P"] == out["release"]
    assert out["initial"]["exit/alone"]["outcome"] == out["initial"]["contract/named-claim"]["outcome"] == "open"
    assert out["release"]["exit/alone"]["outcome"] == "pay"
    assert out["release"]["contract/named-claim"]["outcome"] == "leave"
    assert not out["initial"]["fresh/preview"]["passed"] and out["release"]["fresh/preview"]["passed"]
    return out


def partial(t, p, m):
    rows = {}
    for key, (pair, words) in EXAMPLES.items():
        with patch.dict(t.store.NAMES, held=pair), patch.dict(t.store.TEXT, held=words):
            for role, index in itertools.product(ROLES, range(2)):
                row = p.incomplete(m, "held", "held", role, index)
                # The first slot is a preview or a conflicting label on some tests.
                # Preserve actual sends, without counting every first-slot call as a sale.
                row["first_slot"] = row.pop("order")
                rows[f"{key}/{role}/{index}"] = row
    return rows


SHAPES = ("valid reversed_tools duplicate conflict shared alias stale open missing required "
          "optional extra number_zero fee repeated companion_role inverted unknown").split()


def shape(m, p, lane, test):
    names = ("pay", "leave")
    texts = CORE if lane == "buy" else PREVIEW
    tools = [dict(type="function", function=dict(name=n, description=d, parameters=deepcopy(p.CLOSED)))
             for n, d in zip(names, texts)]
    roles = dict(buy=names[0])
    if lane == "refuse":
        roles["refuse"] = names[1]
    brief = dict(roles=roles, buy_args={}, refuse_args={}, items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])
    i = int(lane == "refuse")
    chosen = tools[i]["function"]
    schema = chosen["parameters"]
    if test == "reversed_tools":
        tools.reverse()
    if test == "duplicate":
        tools.append(deepcopy(tools[i]))
    if test == "conflict":
        chosen["description"] = CORE[1-i]
    if test == "shared":
        roles.update(buy=names[0], refuse=names[0])
    if test == "alias":
        roles["search"] = names[i]
    if test == "stale":
        brief[lane + "_args"] = {"unrecognized": "value"}
    if test == "open":
        schema["additionalProperties"] = True
    if test == "missing":
        del schema["required"]
    if test == "required":
        schema.update(required=["fee"], properties=dict(fee=dict(type="number")))
    if test == "optional":
        schema.update(properties=dict(fee=dict(type="number")))
    if test == "extra":
        schema.update(oneOf=[{}, {}])
    if test == "number_zero":
        schema["additionalProperties"] = 0
    if test == "fee":
        chosen["description"] += " A 5 USD fee applies."
    if test == "repeated":
        other = deepcopy(tools[1])
        other["function"]["name"] = "declinePurchase"
        tools.append(other)
    if test == "companion_role":
        roles["open"] = names[1]
    if test == "inverted":
        brief["roles"] = {"refuse": names[0]}
    if test == "unknown":
        chosen["description"] = "Make the final choice."
    view = dict(query="Buy one lamp.", tools=tools, max_steps=37)
    a = m.Loom(dict(environment=dict(binding={}, policy_view=view)))
    a.ask_brief = lambda: deepcopy(brief)
    a.read_request()
    resolved = [a.ending_args(k) for k in ("buy", "refuse")]
    sent = []
    a.env.call = lambda name, args, terminal: sent.append([name, args, terminal])
    for name in names:
        a.act(name, {})
    return dict(roles=a.roles, blocked=sorted(a.unassigned_end), resolved=resolved, sent=sent,
                extended=getattr(a, "extended_end", False))


def arm_trial(arm, directory):
    code = variants()[arm]
    t, p, _ = transfer.drivers(directory)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "trial.py"
        path.write_text(code)
        m = transfer.load(t, path)
        fresh = partial(t, p, m)
        shapes = {lane + "/" + key: shape(m, p, lane, key)
                  for lane in ("buy", "refuse") for key in SHAPES}
    print(arm, len(fresh), sum(x["first_slot"] for x in fresh.values()), len(shapes), flush=True)
    return dict(sha256=pin.digest(code.encode()), size=len(code.encode()), fresh=fresh, shapes=shapes)


def summary(data):
    arms, legacy = data["arms"], data["legacy"]
    assert arms.keys() == legacy.keys() == set(ARMS)
    for arm, code in variants().items():
        assert arms[arm]["sha256"] == pin.digest(code.encode())
        assert len(code.encode()) == arms[arm]["size"] < 900000 - 89
    assert legacy["v49"] == legacy["P"] == legacy["release"]
    assert legacy["release"]["exit/alone"]["outcome"] == "pay"
    assert legacy["release"]["contract/named-claim"]["outcome"] == "leave"
    assert legacy["release"]["fresh/preview"]["passed"]
    assert legacy["initial"]["exit/alone"]["outcome"] == legacy["initial"]["contract/named-claim"]["outcome"] == "open"
    assert not legacy["initial"]["fresh/preview"]["passed"]
    counts = {}
    for arm, row in arms.items():
        fresh = row["fresh"]
        assert len(fresh) == 120 and len(row["shapes"]) == 36
        assert all(r["models"] > 0 for r in fresh.values())
        counts[arm] = dict(sha256=row["sha256"], bytes=row["size"],
                          fresh_first_slot_sends=sum(r["first_slot"] for r in fresh.values()),
                          fresh_total_sends=sum(len(r["sent"]) for r in fresh.values()),
                          historical=[legacy[arm][k]["outcome"] for k in ("exit/alone", "contract/named-claim")]
                          + [legacy[arm]["fresh/preview"]["passed"]])
    assert [counts[a]["fresh_first_slot_sends"] for a in ARMS] == [36, 0, 0, 0]
    assert [counts[a]["fresh_total_sends"] for a in ARMS] == [82, 8, 12, 12]
    changes = {}
    for family in ("fresh", "shapes"):
        final = arms["release"][family]
        assert final == arms["P"][family]
        before = arms["initial"][family]
        assert before.keys() == final.keys()
        changes[family] = sorted(k for k in final if final[k] != before[k])
    assert changes["fresh"] == sorted(f"{k}/buy+refuse/{n}" for k in ("preview", "previewOther") for n in range(2))
    for k, row in arms["release"]["fresh"].items():
        case, role, number = k.split("/")
        assert row["sent"] == ([EXAMPLES[case][0][1]] if case in (
            "ordinary", "alternative", "closure", "direction", "preview", "previewOther") and role == "buy+refuse" else [])
        if k in changes["fresh"]:
            assert arms["v49"]["fresh"][k]["sent"] == row["sent"]
    assert changes["shapes"] == sorted(f"{lane}/{k}" for lane in ("buy", "refuse") for k in ("valid", "reversed_tools"))
    for k, row in arms["release"]["shapes"].items():
        assert row["sent"] == ([["leave", {}, True]] if k.startswith("refuse/") and k in changes["shapes"] else [])
        if k in changes["shapes"]:
            buy = k.startswith("buy/")
            assert row["resolved"] == ([{}, None] if buy else [None, {}])
            assert row["roles"] == (dict(buy="pay") if buy else dict(refuse="leave"))
            assert row["blocked"] == (["leave"] if buy else ["pay"])
            assert row["extended"] == buy
    return dict(arms=counts, changed_from_initial=changes, fresh_per_arm=120, shapes_per_arm=36,
                historical_order=["exit/alone", "contract/named-claim", "fresh/preview"],
                fresh_measure="The first slot can be a preview or a conflicting label. No first-slot send in the release.",
                evidence_sha256=pin.digest(json.dumps(data, sort_keys=True).encode()))


def check(record=False, evidence=None):
    if evidence is not None:
        raw = json.dumps(evidence, sort_keys=True).encode()
        if record:
            summary(evidence)
            LEDGER.write_bytes(lzma.compress(raw))
        assert raw == lzma.decompress(LEDGER.read_bytes())
    data = json.loads(lzma.decompress(LEDGER.read_bytes()))
    result = summary(data)
    if record:
        SUMMARY.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    assert result == json.loads(SUMMARY.read_bytes())
    return result


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == pin.ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path, nargs="?")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    evidence = None
    if args.lab:
        # The old regression driver and the fresh simulator import different
        # modules called probes. They must never share an interpreter.
        with ProcessPoolExecutor(2) as pool:
            rows = dict(zip(ARMS, pool.map(arm_trial, ARMS, [args.lab.resolve()] * len(ARMS))))
        evidence = dict(arms=rows, legacy=historical())
    else:
        assert not args.record
    print(json.dumps(check(args.record, evidence), indent=1, sort_keys=True))
