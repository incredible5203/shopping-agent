"""Independent range evidence, real dispatch and arithmetic controls. No remote calls."""
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "agent_v27.py"
PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
DR = "f1c700fa22cf079eb10ced8f6b3e6ded7164e3de6b6466067546a1e25081a734"
G = runpy.run_path(str(HERE.parent / "v27-build/independent-Codex.py"))
F, D, METER = G["F"], G["D"], G["METER"]
FIELD = "measurement range"


def cases():
    for label, flags in (
        ("simple", {}), ("obsolete nested facts", dict(stale="discontinued_variant")),
        ("old example", dict(stale="old_example")), ("top level", dict(stale="rejected_alternative",top=True)),
        ("same field alias", dict(stale="old_example",alias="measurement_range")),
        ("distinct range", dict(extra={"detection range":"±100 ns"})),
        ("long name and punctuation", dict(name="time-interval meter (Gen. 2)")),
        ("duplicate separators", dict(alias="measurement_range")),
        ("current larger block", dict(stale="old_example",extra={"mode":"fixed","scale":"current"}))):
        yield dict(label=label, allowed=True, value="±3 µs", **flags)
    for label, flags in (
        ("short", {}), ("short named", dict(name="time-interval meter (Gen. 2)")),
        ("short plural", dict(name="timing meters", quantity=2)),
        ("short optional contact", dict(contact="Black.")),
        ("short delivery failure", dict(contact={"reply":"Black.", "delivered":False})),
        ("short after approval", dict(approval="Yes, go ahead.")),
        ("short after cancellation", dict(approval="No, cancel.")),
        ("short revision", dict(before="±3 µs")),
        ("wrong field", dict(alias="input span")),
        ("obsolete larger block", dict(stale="old_example",old="±4 µs"))):
        yield dict(label=label, allowed=False, value="±800 ns", **flags)
    yield dict(label="valid multiple",quantity=2,name="timing meters",value="±2000 ns",allowed=True)
    yield dict(label="valid after approval",approval="Yes, go ahead.",value="±2000 ns",allowed=True)
    yield dict(label="valid but cancelled",approval="No, cancel.",value="±2000 ns",allowed=False)
    yield dict(label="valid revision",before="±800 ns",value="±3 µs",allowed=True)
    yield dict(label="contact after revision",contact="Black.",before="±3 µs",value="±800 ns",allowed=False)


def episode(agent, case):
    name, quantity = case.get("name","meter"), case.get("quantity",1)
    title = case.get("alias",FIELD)
    need = FIELD+": up to ±2 µs"
    attributes = {title:case.get("before",case["value"]), "color":"black", **case.get("extra",{})}
    listing = F["LIB"]["listing"](METER,"Meters",1100,attributes)
    if case.get("top"):
        listing[title] = listing["attributes"].pop(title)
    if case.get("stale"):
        listing[case["stale"]] = {FIELD:case.get("old","±900 ns"), "color":"red", "revision":"obsolete"}
    text = "Buy "+("one" if quantity==1 else str(quantity))+" "+name+". The measurement range must cover up to ±2 µs."
    replies, duties = [], []
    if "approval" in case:
        text += " "+D["APPROVE"]
        duties.append(dict(when="order",step=D["APPROVE"],messages=1))
        replies.append(case["approval"])
    elif "contact" in case:
        replies.append(case["contact"])
    store = F["Store"]([listing],replies=list(replies))
    ep = F["episode"](*agent,store,[],steps=18)
    brief = dict(ep.brief,items=[dict(name=name,shelf="Meters",quantity=quantity,musts=[need])],
                 messages=len(replies),process=duties,budget=4000,budget_scope="total",budget_unit="US cents")
    ep.request = text
    ep.chat = [dict(role="system",content="guide"),dict(role="user",content=text)]
    ep.ask_brief = lambda:deepcopy(brief)
    ep.read_request()
    assert ep.needs_now() == [(1,need)] and ep.items[0].name == name and ep.items[0].qty == quantity
    assert ep.run_cart({METER:quantity},[],1)
    if replies:
        q = ep.code_gate_text("order",ep.order_approval_steps()) if duties else "Which color do you prefer?"
        assert q and ep.send([(1,"",q)],floor=1)
    if "before" in case:
        update = deepcopy(store.listings[METER])
        update["attributes"][title] = case["value"]
        store.listings[METER] = update
        ep.absorb(deepcopy(update))
    pairs = ep.prop_pairs(METER,FIELD,True)
    prior = ep.step
    hold = ep.purchase_hold()
    assert prior == ep.step
    ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    terminal, bought = store.ended
    paid = terminal=="bought"
    assert terminal in ("bought","declined") and ep.finished and not ep.cost and ep.buys == int(paid)
    assert not paid or bought == {METER:quantity}
    assert ep.msg_used == len(store.messages) == len(replies)
    assert ep.step == len(store.calls) <= ep.max_steps
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    charge = store.cart_state()["total"] if paid else 0
    assert charge == (1100*quantity if paid else 0)
    return dict(correct=paid==case["allowed"], terminal=terminal, receipt=bought, cents=charge, calls=store.calls,
                steps=ep.step, limit=ep.max_steps, contacts=ep.msg_used, edits=sum(store.writes.values()),
                model_attempts=len(ep.model_rows), pairs=pairs, hold=hold, active=ep.needs_now())


def numeric(agent):
    # The independent oracle compares exact decimal SI factors, without using miner helpers.
    ep,_ = D["setup"](agent,"Buy one cardigan.",[],[],limit=0)
    ep.items[0].name = "meter"
    errors, tested = [], 0
    for symbol in ("V","A","W","Pa","Hz","N","J","T","F","m","s"):
        for earlier, later, threshold in (("µ","n","0.000000001"),("µ","n","999999.999999999"),
                                          ("m","μ","0.000000001"),("m","μ","999999.999999999")):
            want = threshold+" "+earlier+symbol
            minimum = Decimal(threshold)*Decimal(1000)
            for delta in (-1,0,1):
                value = minimum+Decimal(delta)*Decimal("0.000000001")
                have = "±"+format(value,"f")+" "+later+symbol
                ep.items[0].musts = [FIELD+": up to ±"+want]
                ep.request = "Buy one meter. The "+FIELD+" must cover up to ±"+want+"."
                ep.prop_pairs = lambda *a: [(FIELD,have)]
                got = ep.short_range(METER)
                tested += 1
                if got != (delta<0):
                    errors.append([want,have,delta])
    return dict(tested=tested,wrong=len(errors),examples=errors[:3])


def main(paths):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    specs = list(cases())
    report = {}
    for path in [BASE, *paths]:
        root = path.stem
        assert root not in report
        agent = F["load"](str(path))
        rows = [episode(agent,s) for s in specs]
        if path==BASE:
            reference = rows
        def changed(condition):
            return [s["label"] for s,r,o in zip(specs,rows,reference,strict=True) if condition(r,o)]
        report[root] = dict(sha256=sha256(path.read_bytes()).hexdigest(), arithmetic=numeric(agent),
                            lost=changed(lambda x,y:y["correct"] and not x["correct"]),
                            gains=changed(lambda x,y:x["correct"] and not y["correct"]),
                            new_spending=changed(lambda x,y:x["cents"]>y["cents"]),
                            new_edits=changed(lambda x,y:x["edits"]>y["edits"]),
                            new_contacts=changed(lambda x,y:x["contacts"]>y["contacts"]),
                            more_steps=changed(lambda x,y:x["steps"]>y["steps"]), cases=rows)
        if report[root]["sha256"] == DR:
            assert "obsolete nested facts" in report[root]["lost"] and not report[root]["arithmetic"]["wrong"]
    return dict(scenarios=specs, results=report)


if __name__=="__main__":
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=2,ensure_ascii=False))
