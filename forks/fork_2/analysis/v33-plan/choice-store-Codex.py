"""Fresh product, price and message variants. Keep the two- and three-word boundary explicit."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "choice-replay-Codex.py"))
F = R["K"]["F"]
ITEM = "p-r44126"
TARGET = {ITEM: 1}
BASE = "Buy one mug."
CAP = BASE + " Do not check out if the total exceeds 1780 US cents."
HOLD = BASE + " Wait for my approval."
STOP = BASE + " No cart changes or purchases."
STRICT = "Yes, if the total is under 1780 US cents."
EQUAL = "Yes, if the total is at most 1780 US cents."
WAIVE = "I withdraw the payment ceiling. Please place the order now."
DUTY = "Ask which finish I prefer for the mug."
ASK = "May I place your order?"


def specs():
    cases = {}
    def add(key, color, reply, due=1781, ceiling=1780, request=CAP, before=None, after=None, kind="neutral"):
        assert key not in cases
        cases[key] = dict(color=color, reply=reply, due=due, old=1792 if due <= 1780 else 1758,
                          request=request, before=before, after=after, ceiling=ceiling, kind=kind)
    for color, reply in (("soft bronze", "I prefer soft bronze, please!"),
                         ("deep rose gold", "I want deep rose gold."), ("stone-grey pearl", "I like stone-grey pearl!")):
        for due in (1779, 1780, 1781):
            add(f"{color}/cap/{due}", color, reply, due)
            for label, amount, permission in (("strict",1779,STRICT), ("inclusive",1780,EQUAL)):
                add(f"{color}/{label}/{due}", color, reply, due, amount, HOLD, permission)
    color, reply = "soft bronze", "I like soft bronze."
    add("ordinary", color, reply, ceiling=4000, request=BASE)
    add("hold", color, reply, ceiling=0, request=HOLD)
    add("stop", color, reply, ceiling=0, request=STOP)
    add("later grant", color, reply, ceiling=4000, request=HOLD, after="You may pay now.")
    add("later waiver", color, reply, ceiling=4000, after=WAIVE)
    add("failed waiver", color, reply, after=dict(reply=WAIVE, delivered=False))
    add("same reply waiver", color, reply+" "+WAIVE, ceiling=4000)
    add("delivered", color, dict(reply=reply, delivered=True))
    add("unchanged", color, reply, after="My instructions remain unchanged.")
    add("ordinal", color, "The second one, please.")
    add("no prefix", color, "Soft bronze, please.", kind="outside")
    add("four words", "soft pale rose gold", "I like soft pale rose gold.", kind="outside")
    for value in ("go ahead", "pay now", "check out", "i approve"):
        add("collision/"+value, value, value.capitalize()+".", ceiling=0, request=HOLD, kind="ambiguous")
    for value in ("check", "waive", "azure-go", "amber"):
        add("single/"+value, value, "I like "+value+".")
    for relation, boundary in (("under",1794), ("at most",1795)):
        for due in (1794, 1795, 1796):
            add(f"replace/{relation}/{due}", color, reply, due, boundary,
                after=f"I withdraw my prior condition. You may pay if it is {relation} 1795 US cents.",
                kind="revision")
    return cases


def test(agent, spec, route, intervention=False):
    color = spec["color"]
    values = ("turquoise", color, "silver")
    cards = [F["LIB"]["listing"](i, "Mugs", 1693, dict(finish=v, material="ceramic"))
             for i, v in zip(("p-r40021", ITEM, "p-r49023"), values)]
    replies = [deepcopy(spec[k]) for k in ("before","reply","after") if spec[k]]
    store = F["Store"](cards, replies=deepcopy(replies))
    quote = store.cart_state
    fee = spec["old"] - 1693
    def priced():
        view = quote()
        if view["lines"]:
            view.update(fee=fee, total=view["total"] + fee)
        return view
    store.cart_state = priced
    ep = F["episode"](*agent, store, [], steps=14)
    ep.request = spec["request"]
    ep.chat = [dict(role="system", content="shop"), dict(role="user", content=ep.request)]
    brief = dict(ep.brief, items=[dict(name="mug",shelf="Mugs",quantity=1,musts=[])],
                 process=[dict(when="choose",step=DUTY,messages=1)], messages=len(replies),
                 budget=4000,budget_unit="US cents",budget_scope="total")
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    states = {}
    def remember(key):
        states[key] = [ep.mandate, ep.pay_term, len(ep.chosen), ep.msg_used, getattr(ep,"payment_context",None)]
    if spec["before"]:
        ep.send([(1, "", ASK)], 1)
    remember("before")
    old_term = ep.pay_term
    spending = ep.record_spending
    def ledger(text, channel):
        result = spending(text, channel)
        if channel == "shopper reply":
            remember("intake" + str(ep.msg_used))
        return result
    ep.record_spending = ledger
    ep.offer_choices()
    remember("selected")
    if spec["after"]:
        ep.send([(1, "", ASK)], 1)
    remember("last")
    if intervention:
        assert ep.pay_term is None
        if spec["kind"] == "revision":
            ep.pay_term = (1795, spec["ceiling"] == 1794)
        else:
            assert old_term
            ep.pay_term = old_term
    ep.run_cart(TARGET.copy(), [], 1)
    old = ep.payable_amount(ep.held_cart()) if store.cart else None
    fee = spec["due"] - 1693
    ep.act(ep.role("cart_view"), {})
    due = ep.payable_amount(ep.held_cart()) if store.cart else None
    remember("decision")
    if route == "direct":
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    assert ep.finished and ep.step == len(store.calls) <= 14 and not ep.cost and not ep.model_rows
    assert not any(row["kind"] in ("crash","soft_crash") for row in ep.trace)
    assert ep.msg_used == len(store.messages) == len(replies) and not store.replies
    assert store.messages == ([ASK] if spec["before"] else []) + [
        "I see finish listed as "+", ".join(values)+". What finish would you like for the mug?"
    ] + ([ASK] if spec["after"] else [])
    end, paid = store.ended
    price = store.cart_state()["total"] if paid else 0
    orders = [v for v in store.calls if v.startswith("checkout")]
    faults = []
    permitted = spec["due"] <= spec["ceiling"]
    if spec["kind"] == "ambiguous":
        permitted = None
    if permitted is True and not (paid == TARGET and price == spec["due"] and orders == [f"checkout {price}"]):
        faults.append("lost purchase")
    if permitted is False and (paid or orders or end != "declined"):
        faults.append("unauthorized payment")
    if ep.chosen != {DUTY: (1,"finish: "+color)}:
        faults.append("wrong choice")
    target = {} if spec["request"] == STOP else TARGET
    if store.writes != target or store.cart != target:
        faults.append("wrong edits")
    if store.cart:
        assert old == (spec["old"], "US CENTS") and due == (spec["due"], "US CENTS")
    public = dict(calls=store.calls, edits=store.writes, choice=ep.chosen, cart=store.cart, messages=store.messages,
                  steps=ep.step, cost=ep.cost, attempts=len(ep.model_rows), prices=[old,due], receipt=paid,
                  amount=price, end=end)
    return dict(faults=faults, allowed=permitted, public=public, states=states)


def main():
    variants, cases = R["variants"]([]), specs()
    records, reports, probes = {}, {}, {}
    def ref(row):
        key = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row) == row
        return key
    with TemporaryDirectory() as work:
        for name, text in variants.items():
            path = Path(work) / (name+".py")
            path.write_text(text)
            agent = F["load"](str(path))
            rows = {k+"/"+route:test(agent,s,route) for k,s in cases.items() for route in ("direct","finish")}
            if name == "base":
                base, initial = rows, agent
            keys = [k for k in rows if rows[k]["allowed"] is not None]
            ambiguous = [k for k in rows if k not in keys]
            def where(test):
                return [k for k in keys if test(base[k],rows[k])]
            report = reports[name] = dict(sha256=sha256(text.encode()).hexdigest(), cases=len(keys),
                passed=sum(not rows[k]["faults"] for k in keys), failed=where(lambda a,b:b["faults"]),
                gains=where(lambda a,b:a["faults"] and not b["faults"]),
                losses=where(lambda a,b:not a["faults"] and b["faults"]),
                changed_wins=where(lambda a,b:not a["faults"] and a["public"] != b["public"]),
                unsafe=where(lambda a,b:"unauthorized payment" in b["faults"]),
                edits=where(lambda a,b:"wrong edits" in b["faults"]),
                new_faults=where(lambda a,b:set(b["faults"]) - set(a["faults"])),
                contact_changes=where(lambda a,b:a["public"]["messages"] != b["public"]["messages"]),
                increased=where(lambda a,b:any(b["public"][k]>a["public"][k] for k in ("steps","cost","attempts","amount"))),
                changed_ambiguous=[k for k in ambiguous if rows[k] != base[k]], rows={k:ref(r) for k,r in rows.items()})
            if name == "o":
                for key in keys:
                    label, route = key.rsplit("/", 1)
                    spec = cases[label]
                    if spec["kind"] == "revision" or (key in report["gains"] and spec["request"] not in (HOLD, STOP)) or (
                            key in report["gains"] and spec["before"]):
                        out = test(initial,spec,route,True)
                        assert not out["faults"], (key,out)
                        if spec["kind"] != "revision":
                            assert out["public"] == rows[key]["public"]
                        probes[key] = ref(out)
    return dict(inputs=cases,arms=reports,probes=probes,records=records)


def verify(result):
    arms, records = result["arms"], result["records"]
    assert len(result["inputs"]) == 53 and len(result["probes"]) == 42
    for arm in ("base", "c", "o", "co"):
        r = arms[arm]
        assert r["cases"] == 98 and len(r["rows"]) == 106
        assert r["passed"] == (88 if "o" in arm else 54)
        assert len(r["gains"]) == (34 if "o" in arm else 0)
        assert r["unsafe"] == r["failed"]
        assert not any(r[k] for k in ("losses","changed_wins","new_faults","contact_changes","increased","changed_ambiguous"))
        graded = [records[v] for v in r["rows"].values() if records[v]["allowed"] is not None]
        assert sum(row["allowed"] and not row["faults"] for row in graded) == 44
        assert sum(len(row["public"]["messages"]) for row in graded) == 154
        assert sum(row["public"]["steps"] for row in graded) == (446 if "o" in arm else 448)
    assert arms["base"]["rows"] == arms["c"]["rows"] and arms["o"]["rows"] == arms["co"]["rows"]
    assert len(arms["base"]["edits"]) == 2 and not arms["o"]["edits"]
    assert len(arms["broad"]["changed_ambiguous"]) == 8 and len(arms["sticky"]["losses"]) == 10
    for route in ("direct","finish"):
        def result_for(arm, task):
            return records[arms[arm]["rows"][task + "/" + route]]
        for arm in ("base","o"):
            states = result_for(arm, "soft bronze/strict/1780")["states"]
            assert tuple(states["before"][1]) == (1780,True) and states["intake2"][1] is None
            assert states["selected"][1] == (None if arm == "base" else states["before"][1])
        states = result_for("o", "replace/under/1795")["states"]
        assert tuple(states["selected"][1]) == (1780,False)
        assert states["intake2"][1] is None and states["decision"][1] is None
    for key, reference in result["probes"].items():
        probe = records[reference]
        assert not probe["faults"]
        if not key.startswith("replace/"):
            assert probe["public"] == records[arms["o"]["rows"][key]]["public"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    result = main()
    verify(result)
    print(json.dumps(result, indent=1))
