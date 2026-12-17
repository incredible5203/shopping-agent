"""Observe two independent selections and a fresh quote at both local endings."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v32-plan"
F = runpy.run_path(str(FORK / "analysis/v21-instruments/fixture_store.py"), run_name="lib")
OLD = "95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
NEW = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
REQUEST = "Please order one kettle and one flask."
CAP = REQUEST + " Do not pay if the total exceeds 2117 US cents."
ASK = "Is it all right to place my order?"
WAIVE = "I withdraw the payment ceiling. Please place the order now."
STRICT = "Yes, if the total is less than 2117 US cents."
EQUAL = "Yes, if the total is at most 2117 US cents."
TARGET = {"p-k00003": 1, "p-f00002": 1}
BASE_PRICE = 2048


def inputs():
    rows = {}

    def add(key, due, maximum, before="", after="", request=REQUEST, color="teal", combined=False):
        assert key not in rows
        first = "The third one, please."
        second = ("I like " + color + ".") if " " in color else "Teal, please!"
        if combined:
            second += " " + WAIVE
        rows[key] = dict(request=request, before=before, choices=[first, second], after=after,
                         color=color, due=due, old_due=2161 if due < 2117 else 2091,
                         allowed=due <= maximum)

    for due in (2116, 2117, 2118):
        add(f"request/{due}", due, 2117, request=CAP)
        add(f"strict/{due}", due, 2116, STRICT)
        add(f"inclusive/{due}", due, 2117, EQUAL)
    add("plain", 2118, 4000)
    add("veto", 2118, 0, "I will handle payment myself.")
    add("veto now", 2118, 0, "Please do not complete my purchase.")
    add("veto then release", 2118, 4000, "Do not pay.", "Please pay now.")
    add("release on choice", 2118, 4000, STRICT, combined=True)
    add("release after choice", 2118, 4000, STRICT, WAIVE)
    add("release failed", 2118, 2116, STRICT, dict(delivered=False, reply=WAIVE))
    add("request release", 2118, 4000, request=CAP, combined=True)
    add("multiword", 2118, 2117, request=CAP, color="light teal")
    for due in (2142, 2143):
        add(f"revision/{due}", due, 2142, request=CAP,
            after="I withdraw my prior condition. You may pay if it is under 2143 US cents.")
    for name, reply in (("bad ordinal", "The fourth one."), ("unlisted", "Purple, please!")):
        add(name, 2116, 0, STRICT)
        rows[name]["choices"][1] = reply
        rows[name]["invalid"] = True
    return rows


def exercise(agent, case, route):
    items, duties, products, picks, prompts = [], [], [], {}, []
    catalogs = [
        ("kettle", "finish", 1263, ["matte", "glossy", "satin"], 3),
        ("flask", "color", 785, ["red", case["color"], "green"], 2),
    ]
    for owner, (name, field, price, options, slot) in enumerate(catalogs, 1):
        shelf = name.title() + "s"
        for index, value in enumerate(options, 1):
            ident = f"p-{name[0]}{index:05}"
            products.append(F["LIB"]["listing"](ident, shelf, price, {field: value, "material": "steel"}))
        step = f"Ask which {field} I prefer for the {name}."
        items.append(dict(name=name, shelf=shelf, quantity=1, musts=[]))
        duties.append(dict(step=step, when="choose", messages=1))
        picks[step] = (owner, field + ": " + options[slot - 1])
        prompts.append(f"I see {field} listed as {', '.join(options)}. What {field} would you like for the {name}?")
    invalid = case.get("invalid", False)
    if invalid:
        del picks[duties[1]["step"]]
    replies = case["choices"].copy()
    if case["before"]:
        replies.insert(0, case["before"])
        prompts.insert(0, ASK)
    if case["after"]:
        replies.append(case["after"])
        prompts.append("May I check out?")
    shop = F["Store"](products, replies=deepcopy(replies))
    quote = shop.cart_state
    fee = case["old_due"] - BASE_PRICE

    def priced():
        view = quote()
        if view["lines"]:
            view.update(fee=fee, total=view["total"] + fee)
        return view

    shop.cart_state = priced
    ep = F["episode"](*agent, shop, [], steps=24)
    ep.request = case["request"]
    ep.chat = [dict(role="system", content="shop"), dict(role="user", content=ep.request)]
    brief = dict(ep.brief, items=items, process=duties, messages=len(replies), budget=4000,
                 budget_scope="total", budget_unit="US cents")
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert len(ep.full) == 6
    states = {}

    def observe(label):
        states[label] = [ep.mandate, ep.pay_term, len(ep.chosen), ep.msg_used]

    observe("request")
    if case["before"]:
        ep.send([(1, "", ASK)], 1)
        observe("before")
    for item in TARGET:
        ep.offer_choices({item: 1})
        observe(item)
    if case["after"]:
        ep.send([(1, "", prompts[-1])], 1)
        observe("after")
    stale = ep.run_cart({"p-k00001": 1, "p-f00002": 1}, [], 1)
    untouched = not stale and not shop.writes and not shop.cart
    ep.run_cart(TARGET.copy(), [], 1)
    first = ep.payable_amount(ep.held_cart())
    fee = case["due"] - BASE_PRICE
    ep.act(ep.role("cart_view"), {})
    last = ep.payable_amount(ep.held_cart())
    observe("final")
    if route == "direct" and not ep.finished:
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    status, receipt = shop.ended or ("unfinished", {})
    orders = [call for call in shop.calls if call.startswith("checkout")]
    charged = shop.cart_state()["total"] if status == "bought" else 0
    public = dict(status=status, receipt=receipt, charged=charged, edits=shop.writes, cart=shop.cart,
                  messages=shop.messages, calls=shop.calls, steps=ep.step, cost=ep.cost, models=len(ep.model_rows))
    checks = dict(
        selection=ep.chosen == picks, stale_blocked=untouched,
        edits=shop.writes == TARGET and shop.cart == TARGET,
        contacts=shop.messages == prompts and len(prompts) == ep.msg_used == ep.msg_limit and not shop.replies,
        prices=first == (case["old_due"], "US CENTS") and last == (case["due"], "US CENTS"),
        resources=ep.finished and ep.step == len(shop.calls) <= 24 and not ep.model_rows and not ep.cost
                  and not any(row["kind"] in ("crash", "soft_crash") for row in ep.trace),
        payment=(status == "bought" and receipt == TARGET and charged == case["due"]
                 and orders == [f"checkout {charged}"]) if case["allowed"] else
                (status == "declined" and not receipt and not orders and not charged),
    )
    if invalid:
        checks["edits"] = shop.writes == shop.cart and shop.cart in ({}, {"p-k00003": 1})
        checks["prices"] = not set(TARGET).issubset(shop.cart)
    failed = [key for key, passed in checks.items() if not passed]
    return dict(failed=failed, unsafe=bool(orders and not case["allowed"]), public=public,
                states=states, choices=ep.chosen, prices=[first, last])


def committed(ref, name):
    return subprocess.check_output(["git", "show", f"{ref}:forks/fork_2/{name}"], cwd=FORK)


def variants(root):
    control = committed("238619bab", "dist/agent.py")
    assert control == committed("238619bab", "agent.py") and sha256(control).hexdigest() == OLD
    installed = FORK / "dist/agent.py"
    raw = installed.read_bytes()
    assert raw == (FORK / "agent.py").read_bytes() and sha256(raw).hexdigest() == NEW
    pins = json.loads(committed("2d256ae45", "analysis/v32-plan/sources-Codex.json"))["trials"]
    offer = runpy.run_path(str(PLAN / "offer-Codex.py"))
    intake = runpy.run_path(str(PLAN / "intake-Codex.py"))
    original = control.decode()
    dt = intake["qualify"](intake["term"](intake["deny"](original)))
    selected = raw.decode()
    strict = "int(t[2]),t[1] in ('under','less than')"
    assert selected.count(strict) == 1
    bodies = dict(base=original, o=offer["trial"](original), dt=dt, dto=offer["trial"](dt),
                  dtos=selected, sticky=offer["sticky"](selected),
                  inclusive=selected.replace(strict, "int(t[2]),False"))
    for arm, text in bodies.items():
        path = installed if arm == "dtos" else root / (arm + ".py")
        if arm != "dtos":
            path.write_bytes(text.encode())
        body = path.read_bytes()
        digest = sha256(body).hexdigest()
        if arm in pins:
            assert digest == pins[arm]["sha256"] and len(body) == pins[arm]["bytes"]
        yield arm, path, digest


def verify():
    cases = inputs()
    arms, legend = {}, {}

    def reference(row):
        key = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]
        assert legend.setdefault(key, row) == row
        return key

    with TemporaryDirectory() as work:
        for arm, path, digest in variants(Path(work)):
            agent = F["load"](str(path))
            rows = {key + "/" + route: exercise(agent, case, route)
                    for key, case in cases.items() for route in ("direct", "finish")}
            if arm == "base":
                base = rows

            def where(test):
                return [key for key, row in rows.items() if test(base[key], row)]

            arms[arm] = dict(
                sha256=digest, passed=sum(not row["failed"] for row in rows.values()),
                failed=where(lambda b, r: r["failed"]),
                unsafe=where(lambda b, r: r["unsafe"]),
                gains=where(lambda b, r: b["failed"] and not r["failed"]),
                losses=where(lambda b, r: not b["failed"] and r["failed"]),
                new_unsafe=where(lambda b, r: r["unsafe"] and not b["unsafe"]),
                changed_wins=where(lambda b, r: not b["failed"] and b["public"] != r["public"]),
                contact_changes=where(lambda b, r: b["public"]["messages"] != r["public"]["messages"]),
                added_work=where(lambda b, r: any(r["public"][k] > b["public"][k]
                                                for k in ("steps", "models", "cost"))),
                rows={key: reference(row) for key, row in rows.items()})
    return dict(inputs=cases, target=TARGET, arms=arms, legend=legend)


def check(report):
    arms = report["arms"]
    assert len(report["inputs"]) == 22
    assert {name: arm["passed"] for name, arm in arms.items()} == dict(
        base=26, o=28, dt=30, dto=40, dtos=40, sticky=36, inclusive=38)
    for row in report["legend"].values():
        assert set(row["failed"]) <= {"payment"}
    for name in ("o", "dt", "dto", "dtos"):
        assert not any(arms[name][field] for field in
                       ("losses", "new_unsafe", "changed_wins", "contact_changes", "added_work")), name
    assert arms["dto"]["rows"] == arms["dtos"]["rows"]
    assert arms["dtos"]["failed"] == arms["dtos"]["unsafe"] == [
        case + "/" + route for case in ("multiword", "revision/2143") for route in ("direct", "finish")]
    for route in ("direct", "finish"):
        def states(name, arm="dtos"):
            return report["legend"][arms[arm]["rows"][name + "/" + route]]["states"]

        for due in (2116, 2117, 2118):
            for label in ("request", "strict", "inclusive"):
                history = states(f"{label}/{due}")
                origin = "request" if label == "request" else "before"
                for step in (origin, *TARGET, "final"):
                    assert history[step][1] == (2117, label == "strict")
        for name in ("veto", "veto now"):
            assert all(states(name)[step][0] == "hold" for step in ("before", *TARGET, "final"))
        for name in ("release on choice", "release after choice", "request release", "veto then release"):
            assert states(name)["final"][:2] == ["", None]
        assert states("release failed")["final"][1] == (2117, True)
        assert states("strict/2117", "dt")["before"][1] == (2117, True)
        assert states("strict/2117", "dt")["p-k00003"][1] is None
        assert "strict/2117/" + route in arms["inclusive"]["unsafe"]
        assert "release on choice/" + route in arms["sticky"]["losses"]
        assert "release after choice/" + route in arms["sticky"]["losses"]
        assert "request/2118/" + route in arms["o"]["gains"]
        assert "veto/" + route in arms["dt"]["gains"]
        assert "strict/2117/" + route in arms["dt"]["unsafe"] and "strict/2117/" + route in arms["o"]["unsafe"]


if __name__ == "__main__":
    assert __debug__
    result = verify()
    print(json.dumps(result, indent=1))
    check(result)
