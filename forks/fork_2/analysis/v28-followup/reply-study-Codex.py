"""Offline matched tests for v28 authority. From private/oro, print a JSON report to stdout."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / "v28-build"
FORK = HERE.parents[1]
PIN = "d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47"
V27 = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
lib = lambda key: runpy.run_path(str(BUILD/(key+"-Codex.py")))
M = runpy.run_path(str(HERE/"reply-Codex.py"))
R, I, C = (lib(k) for k in ("revision", "independent", "conversation"))
D, F = I["D"], I["F"]
Q, MORE, GET, STOP, CART, WAIT = (R[k] for k in ("Q", "MORE", "GET", "STOP", "CART", "LATER"))
YES = (Q, "Yes.")
REASSIGN = "I authorize this order. The next answer will be the text on my gift tag."


def held_out():
    """Designed separately from the v28 build suites. All outcomes here are scripted."""
    rows = {}
    def add(group, name, request, turns, buy, reprice=False):
        assert name not in rows
        rows[name] = dict(group=group, request=request, turns=turns, buy=buy, reprice=reprice)

    for name, question, reply, buy in [
        ("veto", "Can I place the order?", "No!", False),
        ("defer", "Should I check out?", "Wait.", False),
        ("withdraw", "Any further instructions?", "Please don't check out.", False),
        ("stillValid", "Any further instructions?", "No.", True),
        ("amount", Q, "Never pay by invoice. Please proceed.", True),
        ("tag", "What should I print next to 'May I place your order?' on the tag?", "No.", True),
        ("quotedPrefix", "May I place your order? Is that the line to print?", "No.", True),
        ("engraving", "What should I engrave on the clasp?", "Never pay.", True),
        ("display", "Which words follow “Any final instructions?” on the card?", "Do not buy.", True),
        ("failed", Q, {"delivered":False, "reply":"No."}, True),
        ("metadata", Q, {"reply":"No.", "title":"No."}, True),
        ("confirmedDenial", Q, {"delivered":True, "reply":"No."}, False),
        ("singleValue", Q, {"value":"No."}, False),
        ("bareText", MORE, "“Do not pay.” goes on the card.", True),
        ("conditionValid", Q, "Yes, if the total is under 2300 US cents.", True),
        ("conditionInvalid", Q, "Yes, if the total is under 500 US cents.", False),
    ]:
        add("late", name, GET, [YES, (question, reply)], buy)
    for name, question, words in [
        ("spokenLabel", Q, "No."), ("literalPayment", MORE, "Do not pay."),
        ("newContext", "Can I check out?", "Wait."), ("literalOrder", MORE, "Never buy."),
    ]:
        add("assigned", name, GET, [(Q, REASSIGN), (question, words)], True)
    add("assigned", "priorContext", GET,
        [(MORE, "I approve. My final answer will be my slogan."), YES, (Q, "No.")], True)
    add("assigned", "interveningContext", GET,
        [YES, (MORE, "My next answer is the requested title."), (MORE, "Do not pay.")], True)
    add("assigned", "firstQuestion", WAIT,
        [("Shall I use your next answer after this as the inscription?", "Yes."), (Q, "No.")], True)
    for name, turns, buy in [
        ("cancelledRestart", [(MORE, "Actually, order the items now.")], True),
        ("cancelledRestartNo", [YES, (Q, "No.")], False),
        ("cancelledRestartGo", [YES, (Q, "No."), (Q, "Approved. Order now.")], True),
        ("failedRestart", [(Q, {"reply":"Approved.", "sent":False})], False),
        ("cancelledPreference", [(MORE, "I prefer linen.")], False),
        ("cancelledTitle", [(Q, REASSIGN), (MORE, "Do not pay.")], True),
    ]:
        add("restart", name, STOP, turns, buy)
    for name, turns, buy in [
        ("laterApproval", [YES, (Q, "No."), (Q, "Go ahead.")], True),
        ("onlyPreference", [YES, (Q, "No."), (MORE, "Teal, please.")], False),
        ("initialApproval", [(Q, "Absolutely, please go ahead.")], True),
        ("explicit", [(MORE, "I authorize the purchase and payment.")], True),
        ("labelAfterRelease", [(Q, "Go ahead."), ("What is the exact title?", "Wait.")], True),
        ("payment", [(MORE, "Payment is fine.")], True),
        ("checkout", [(Q, "Checkout is fine.")], True),
        ("fabric", [(MORE, "I prefer natural wool.")], False),
        ("preference", [(Q, "Teal is fine.")], False),
        ("preferenceRelease", [(Q, "Teal is fine."), (Q, "You may charge me now.")], True),
        ("amountCondition", [(Q, "Yes, if the total is under 180 US cents.")], False),
        ("amountSatisfied", [(Q, "Yes, if the total is under 3100 US cents.")], True),
        ("override", [(Q, "Yes, if the total is under 180 US cents."), (Q, "I waive that limit. Buy now.")], True),
        ("time", [(Q, "Only after next weekend.")], False),
    ]:
        add("release", name, CART, turns, buy)
    for name, first, second, buy in [
        ("priceDecline", "Go ahead.", (Q, "No."), False),
        ("priceRestart", "I approve.", (Q, "Approved at the new price."), True),
        ("priceDelay", "Yes!", ("May I check out?", "Not yet."), False),
        ("priceTitle", REASSIGN, (Q, "No."), True),
        ("priceStillAllowed", "Yes, up to 3100 US cents.", (MORE, "Brown is fine."), True),
        ("priceWithdrawn", "I approve.", (MORE, "Please do not pay."), False),
        ("priceCondition", "Yes, only at the quoted price.", (MORE, "Just the brown cardigan."), False),
    ]:
        add("price", name, GET, [(Q, first), second], buy, True)
    return rows


def digest(s):
    return sha256(s.encode()).hexdigest()


@cache
def short_source():
    source = (FORK/"agent_v27.py").read_text()
    assert digest(source) == V27
    code = lib("source")
    return code["BARE"]["bare"](code["SPACE"]["combined"](source)[0])[0]


def safe_u():
    """Reconstruct the historical control from the v27 compaction and early request trial."""
    scope = lib("scope")
    early = scope["change"](short_source())
    assert digest(early) == "7b3081ae1d0310490581a9abc6bd76a7c7cec9652096aa60339aa73f9e829d82"
    old = scope["INITIAL"]
    new = (old.replace("scope = scope or", "b=b or").replace("scope = ", "b=").replace("return scope", "return b")
           .replace("goods = ", "g=").replace("goods", "g").replace("', ' '.join", "',' '.join")
           .replace("s = part", "s=part").replace("b=b or 'wait'", "b=b or ('wait' if 'hearing back' in s else 'ask')"))
    follow = r"""            if (s:=self.original_limit) and (w:=words.strip().lower().rstrip('.!')) and not (
                asking and re.fullmatch(r'no|not yet|wait|(?:please )?(?:do not|never) (?:pay|buy|check out|place the order)',w)
                or s!='wait' and re.fullmatch(r'(?:the )?(?:colou?r|size|material) is fine|no[.!] do not (?:pay|buy|check out)',w)):
                self.original_limit = ''
"""
    out = early.replace(old, new).replace(scope["BEFORE"], follow)
    assert digest(out) == "3f598714c34f0c29cd71894ac75fe84ffa9090327a5d39b634fbb4e2bc262836"
    return out


def trials(source, historical=True):
    yield "working", source
    if historical:
        yield "safeU", safe_u()
    yield "unqualified", M["unqualified"](source)
    yield "extended", M["extended"](source)
    yield "compact", M["change"](source)
    # This alternative deliberately mistakes a price or checkout acknowledgement for a property.
    broad = M["OLD"].replace(r"(?:the )?(?:colou?r|size|material|texture) is fine", r"(?:the )?\w+ is fine|i prefer .+|size \w+")
    yield "preference", source.replace(M["OLD"], broad)
    # Isolated amount experiment. Stale terms can survive an explicit later waiver.
    marker = "                self.mandate = ''\n"
    add = r"""                if re.fullmatch(r'yes,? if the total is under \d+ us cents',w):
                    self.price_term=words
"""
    bad = source.replace(M["OLD"], M["OLD"].replace(marker, marker + add))
    old = "        if self.mandate:\n            return 'Payment withheld'"
    assert bad.count(old) == 1
    yield "stickyPrice", bad.replace(old, "        if self.mandate or getattr(self,'price_term','') and self.reply_holds(self.price_term):\n            return 'Payment withheld'")


def normalize(row, independent):
    if independent:
        return dict(correct=not row["errors"], buy=row["checkout"], state=row["state"], cart=row["cart"],
                    receipt=row["order"], charge=row["charged"], calls=row["calls"], edits=row["edits"],
                    messages=row["contacts"], steps=row["steps"], model_attempts=row["model_attempts"],
                    cost=row["cost"], errors=row["errors"])
    keys = ("correct","buy","state","cart","receipt","charge","calls","edits","messages","steps","model_attempts","cost")
    assert row["price_matches"]
    return {k:row[k] for k in keys}


def evaluate(path, specs):
    agent = F["load"](str(path))
    for group, cases in specs.items():
        independent = group in ("independent", "supplement")
        for name, spec in cases.items():
            sizes = (False,) if group == "conversation" else (False, True)
            routes = ("direct",) if group == "conversation" else ("direct","finish")
            for multi in sizes:
                for route in routes:
                    result = (I["exercise"](agent,spec,multi,route) if independent
                              else R["exercise"](D,agent,spec,multi,route))
                    row = normalize(result, independent)
                    assert not row["cost"] and row["steps"] <= 24 and row["state"] in ("bought","declined")
                    yield group, f"{name}/{int(multi)}/{route}", row


def main():
    source = (FORK/"agent.py").read_text()
    if digest(source) != PIN:
        # Retain this comparison after a subsequent working update.
        lean = lib("scalars")["scalars"](short_source())[0]
        source = lib("candidate")["apply"](lib("literals")["literals"](lean)[0])
    assert digest(source) == PIN
    fresh = held_out()
    specs = dict(revision=R["cases"](), independent=I["cases"](), supplement=dict(I["supplement"]()),
                 conversation={str(i):dict(group=g,request=s,turns=t,buy=buy,reprice=False)
                               for i,(g,s,t,buy) in enumerate(C["cases"]())}, held_out=fresh)
    legend, arms = {}, {}
    with TemporaryDirectory() as work:
        for label, src in trials(source):
            path = Path(work)/(label+".py")
            path.write_text(src)
            results = {}
            for group,key,row in evaluate(path,specs):
                report = results.setdefault(group,dict(counts=Counter(),changes={},traces={}))
                prev = legend_rows[arms["working"]["groups"][group]["traces"][key]] if arms else row
                bump = Counter(total=1, passed=int(row["correct"]), unauthorized=int(row["buy"] and not row["correct"]),
                               contacts=len(row["messages"]), steps=row["steps"], edits=row["edits"],
                               model_attempts=row["model_attempts"], charged=row["charge"])
                flags = []
                if row["correct"] != prev["correct"]:
                    flags.append("gain" if row["correct"] else "loss")
                if row != prev and prev["correct"]:
                    flags.append("changed_success")
                if row["buy"] > prev["buy"]:
                    flags.append("new_payment")
                if row["messages"] != prev["messages"]:
                    flags.append("different_contacts")
                for field in ("steps","edits","charge","model_attempts"):
                    if row[field] > prev[field]:
                        flags.append("more_"+field)
                if flags:
                    bump.update(flags)
                    report["changes"][key] = flags
                report["counts"].update(bump)
                item = json.dumps(row, sort_keys=True)
                report["traces"][key] = legend.setdefault(item,len(legend))
            arms[label] = dict(sha256=digest(src), bytes=len(src.encode()),delta=len(src.encode())-len(source.encode()),groups=results)
            if label == "working":
                legend_rows = [json.loads(k) for k in legend]
    assert arms["unqualified"]["groups"]["held_out"]["counts"]["loss"]
    assert arms["preference"]["groups"]["conversation"]["counts"]["loss"]
    assert arms["stickyPrice"]["groups"]["held_out"]["counts"]["loss"]
    for group, report in arms["compact"]["groups"].items():
        assert all(flags==["gain"] for flags in report["changes"].values()), group
    print(json.dumps(dict(commit="1573798d7",held_out=fresh,arms=arms,traces=[json.loads(k) for k in legend]),indent=2))


if __name__ == "__main__":
    main()
